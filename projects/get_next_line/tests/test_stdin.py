from framework import TestSuite, c_bytes
from gnl_helpers import split_lines

suite = TestSuite("stdin")

BUFFER_SIZES = [1, 3, 42, 9999]

# Replaces stdin with a pipe. A forked writer sends each chunk with a
# short pause in between, so read() returns less than BUFFER_SIZE
# before the end of input is reached.
PIPE_STDIN = """
#include <sys/wait.h>

static pid_t pipe_stdin(const unsigned char *content, const size_t *chunks,
    size_t count)
{
    int fds[2];
    pid_t pid;

    if (pipe(fds) < 0)
        return -1;

    pid = fork();

    if (pid < 0)
        return -1;

    if (pid == 0)
    {
        close(fds[0]);

        for (size_t i = 0; i < count; i++)
        {
            if (write(fds[1], content, chunks[i]) < 0)
                _exit(1);
            content += chunks[i];
            usleep(20000);
        }

        close(fds[1]);
        _exit(0);
    }

    close(fds[1]);

    if (dup2(fds[0], 0) < 0)
        return -1;

    close(fds[0]);
    return pid;
}
"""

FILE_STDIN = """
static int file_stdin(const unsigned char *content, size_t size)
{
    char path[] = "/tmp/gnl_test_XXXXXX";
    int fd = mkstemp(path);

    if (fd < 0)
        return -1;

    if (size > 0 && write(fd, content, size) != (ssize_t)size)
    {
        close(fd);
        unlink(path);
        return -1;
    }

    close(fd);
    fd = open(path, O_RDONLY);
    unlink(path);

    if (fd < 0 || dup2(fd, 0) < 0)
        return -1;

    close(fd);
    return 0;
}
"""


def read_stdin(c, chunks, buffer_size, use_pipe):
    content = b"".join(chunks)
    expected = split_lines(content)
    calls = len(expected) + 2

    if use_pipe:
        sizes = ", ".join(str(len(chunk)) for chunk in chunks) or "0"
        setup = f"""
        size_t chunks[] = {{{sizes}}};
        pid_t pid = pipe_stdin(content, chunks, {len(chunks)});

        if (pid < 0)
            return 1;
        """
        cleanup = """
        waitpid(pid, NULL, 0);
        """
        helper = PIPE_STDIN
    else:
        setup = f"""
        if (file_stdin(content, {len(content)}) < 0)
            return 1;
        """
        cleanup = ""
        helper = FILE_STDIN

    test = (
        c.include("string.h")
        .function(helper)
        .cflag(f"-DBUFFER_SIZE={buffer_size}")
        .code(f"""
        unsigned char content[] = {{{c_bytes(content) or "0"}}};
        {setup}
        for (int i = 0; i < {calls}; i++)
        {{
            char name[32];
            char *line = get_next_line(0);

            snprintf(name, sizeof(name), "null_%d", i);
            TEST_VALUE(name, "%d", line == NULL);

            snprintf(name, sizeof(name), "line_%d", i);
            TEST_BUFFER(name, line, line ? strlen(line) : 0);

            free(line);
        }}
        {cleanup}
        return 0;
    """)
    )

    for i, line in enumerate(expected):
        test.value(f"null_{i}").equals(
            "0",
            f"Call {i + 1} returned NULL, expected {line!r}",
        )
        test.buffer(f"line_{i}").equals(
            line,
            f"Call {i + 1} returned the wrong line",
        )

    for i in range(len(expected), calls):
        test.value(f"null_{i}").equals(
            "1",
            f"Call {i + 1} should return NULL (end of input)",
        )

    test.return_value().equals(0, "Could not set up stdin")

    test.assert_now()


INPUTS = [
    ("empty input", []),
    ("one line", [b"hello\n"]),
    ("no final newline", [b"first\nsecond"]),
    ("only newlines", [b"\n\n\n"]),
    ("line split across writes", [b"hel", b"lo wo", b"rld\n"]),
    ("newline in its own write", [b"first", b"\n", b"second", b"\n"]),
    ("several lines per write", [b"a\nb\nc", b"\nd\n", b"e"]),
    ("long line in pieces", [b"x" * 3000, b"y" * 3000, b"\n"]),
]


def register(name, chunks, buffer_size, use_pipe):
    kind = "pipe" if use_pipe else "file"

    @suite.case(f"{name}, {kind} (BUFFER_SIZE={buffer_size})")
    def test(c):
        read_stdin(c, chunks, buffer_size, use_pipe)


for name, chunks in INPUTS:
    for buffer_size in BUFFER_SIZES:
        register(name, chunks, buffer_size, True)

for name, chunks in INPUTS[:4]:
    for buffer_size in BUFFER_SIZES:
        register(name, chunks, buffer_size, False)
