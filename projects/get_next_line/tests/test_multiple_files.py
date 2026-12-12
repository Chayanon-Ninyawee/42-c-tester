from framework import TestSuite, c_bytes
from gnl_helpers import OPEN_CONTENT, split_lines

suite = TestSuite("multiple files")

BUFFER_SIZES = [1, 3, 42, 9999]


def read_files(c, contents, buffer_size):
    """Reads each file to the end, one after the other."""

    declarations = []
    reads = []

    for index, content in enumerate(contents):
        calls = len(split_lines(content)) + 1

        declarations.append(f"""
        unsigned char content_{index}[] = {{{c_bytes(content) or "0"}}};
        """)

        reads.append(f"""
        fd = open_content(content_{index}, {len(content)});

        if (fd < 0)
            return 1;

        for (int i = 0; i < {calls}; i++)
        {{
            char *line = get_next_line(fd);

            snprintf(name, sizeof(name), "null_{index}_%d", i);
            TEST_VALUE(name, "%d", line == NULL);

            snprintf(name, sizeof(name), "line_{index}_%d", i);
            TEST_BUFFER(name, line, line ? strlen(line) : 0);

            free(line);
        }}

        close(fd);
        """)

    test = (
        c.include("string.h")
        .function(OPEN_CONTENT)
        .cflag(f"-DBUFFER_SIZE={buffer_size}")
        .code(f"""
        char name[32];
        int fd;
        {"".join(declarations)}
        {"".join(reads)}
        return 0;
    """)
    )

    for index, content in enumerate(contents):
        expected = split_lines(content)

        for i, line in enumerate(expected):
            test.value(f"null_{index}_{i}").equals(
                "0",
                f"File {index + 1}, call {i + 1} returned NULL, expected {line!r}",
            )
            test.buffer(f"line_{index}_{i}").equals(
                line,
                f"File {index + 1}, call {i + 1} returned the wrong line",
            )

        test.value(f"null_{index}_{len(expected)}").equals(
            "1",
            f"File {index + 1} should end with NULL",
        )

    test.return_value().equals(0, "Could not create the test files")

    test.assert_now()


FILES = [
    (
        "two files",
        [b"first\nsecond\n", b"third\nfourth\n"],
    ),
    (
        "first file without final newline",
        [b"first\nsecond", b"third\nfourth"],
    ),
    (
        "empty file in between",
        [b"first\n", b"", b"second\n"],
    ),
    (
        "long then short",
        [b"x" * 500 + b"\n" + b"y" * 500, b"a\nb\n"],
    ),
]


def register(name, contents, buffer_size):
    @suite.case(f"{name} (BUFFER_SIZE={buffer_size})")
    def test(c):
        read_files(c, contents, buffer_size)


for name, contents in FILES:
    for buffer_size in BUFFER_SIZES:
        register(name, contents, buffer_size)
