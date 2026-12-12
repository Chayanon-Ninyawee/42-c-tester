from framework import TestSuite, c_bytes
from gnl_helpers import OPEN_CONTENT, split_lines

suite = TestSuite("read file")

BUFFER_SIZES = [1, 3, 42, 9999, 10000000]

# Huge buffers make every read() expensive, so long inputs skip them
SMALL_BUFFER_SIZES = [1, 3, 42, 9999]


def read_all(c, content, buffer_size=None):
    expected = split_lines(content)

    # Two extra calls: the first must return NULL at EOF, the second
    # checks that calling again after EOF still returns NULL
    calls = len(expected) + 2

    builder = c.include("string.h").function(OPEN_CONTENT)

    if buffer_size is not None:
        builder = builder.cflag(f"-DBUFFER_SIZE={buffer_size}")

    test = builder.code(f"""
        unsigned char content[] = {{{c_bytes(content) or "0"}}};
        int fd = open_content(content, {len(content)});

        if (fd < 0)
            return 1;

        for (int i = 0; i < {calls}; i++)
        {{
            char name[32];
            char *line = get_next_line(fd);

            snprintf(name, sizeof(name), "null_%d", i);
            TEST_VALUE(name, "%d", line == NULL);

            snprintf(name, sizeof(name), "line_%d", i);
            TEST_BUFFER(name, line, line ? strlen(line) : 0);

            free(line);
        }}

        close(fd);
        return 0;
    """)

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
            f"Call {i + 1} should return NULL (end of file)",
        )

    test.return_value().equals(0, "Could not create the test file")

    test.assert_now()


CONTENTS = [
    ("empty file", b""),
    ("one line with newline", b"hello\n"),
    ("one line without newline", b"hello"),
    ("one character", b"a"),
    ("only a newline", b"\n"),
    ("only newlines", b"\n\n\n\n\n"),
    ("multiple lines with newline", b"first\nsecond\nthird\n"),
    ("multiple lines without newline", b"first\nsecond\nthird"),
    ("empty lines in the middle", b"first\n\n\nsecond\n\nthird"),
    ("leading empty lines", b"\n\nfirst\nsecond\n"),
    ("trailing empty lines", b"first\nsecond\n\n\n"),
    ("single characters", b"a\nb\nc\nd\ne\n"),
    ("line of exactly 42 characters", b"x" * 42 + b"\n" + b"y" * 42),
    ("lines around 42 characters", b"a" * 41 + b"\n" + b"b" * 43 + b"\n" + b"c" * 42),
    ("whitespace and tabs", b"  \t \n\t\n   x   \n"),
    ("non-ascii bytes", "héllo wörld\n日本語\n".encode()),
]

LONG_CONTENTS = [
    ("long line (10000 characters)", b"L" * 10000),
    ("long line with newline", b"L" * 10000 + b"\n"),
    ("long lines mixed with short", b"a\n" + b"B" * 5000 + b"\nc\n" + b"D" * 3000),
    (
        "1000 short lines",
        b"".join(f"line {i}\n".encode() for i in range(1000)),
    ),
    (
        "lines of increasing length",
        b"".join(b"x" * i + b"\n" for i in range(100)),
    ),
]


def register(name, content, buffer_size):
    @suite.case(f"{name} (BUFFER_SIZE={buffer_size})")
    def test(c):
        read_all(c, content, buffer_size)


for name, content in CONTENTS:
    for buffer_size in BUFFER_SIZES:
        register(name, content, buffer_size)

for name, content in LONG_CONTENTS:
    for buffer_size in SMALL_BUFFER_SIZES:
        register(name, content, buffer_size)


@suite.case("compiles without -D BUFFER_SIZE")
def test_default_buffer_size(c):
    read_all(c, b"first\nsecond\nthird")
