from framework import TestSuite, c_bytes
from gnl_helpers import OPEN_CONTENT, split_lines

suite = TestSuite("multiple fd (bonus)")

BUFFER_SIZES = [1, 3, 42, 9999]


def interleave(c, contents, order, buffer_size):
    """Calls get_next_line() on the files in the given order of indexes."""

    declarations = []
    opens = []
    calls = []
    expected = []
    positions = [0] * len(contents)

    for index, content in enumerate(contents):
        declarations.append(f"""
        unsigned char content_{index}[] = {{{c_bytes(content) or "0"}}};
        """)
        opens.append(f"""
        fds[{index}] = open_content(content_{index}, {len(content)});

        if (fds[{index}] < 0)
            return 1;
        """)

    for call, index in enumerate(order):
        lines = split_lines(contents[index])
        position = positions[index]
        positions[index] += 1

        calls.append(f"""
        line = get_next_line(fds[{index}]);
        TEST_VALUE("null_{call}", "%d", line == NULL);
        TEST_BUFFER("line_{call}", line, line ? strlen(line) : 0);
        free(line);
        """)

        expected.append((index, lines[position] if position < len(lines) else None))

    test = (
        c.include("string.h")
        .function(OPEN_CONTENT)
        .cflag(f"-DBUFFER_SIZE={buffer_size}")
        .code(f"""
        int fds[{len(contents)}];
        char *line;
        {"".join(declarations)}
        {"".join(opens)}
        {"".join(calls)}
        for (int i = 0; i < {len(contents)}; i++)
            close(fds[i]);

        return 0;
    """)
    )

    for call, (index, line) in enumerate(expected):
        if line is None:
            test.value(f"null_{call}").equals(
                "1",
                f"Call {call + 1} (file {index + 1}) should return NULL",
            )
            continue

        test.value(f"null_{call}").equals(
            "0",
            f"Call {call + 1} (file {index + 1}) returned NULL, expected {line!r}",
        )
        test.buffer(f"line_{call}").equals(
            line,
            f"Call {call + 1} (file {index + 1}) returned the wrong line",
        )

    test.return_value().equals(0, "Could not create the test files")

    test.assert_now()


THREE_FILES = [
    b"a1\na2\na3\na4\n",
    b"b1\nb2\nb3\nb4\n",
    b"c1\nc2\nc3\nc4\n",
]

CASES = [
    (
        "round robin",
        THREE_FILES,
        [0, 1, 2] * 5,
    ),
    (
        "irregular order",
        THREE_FILES,
        [0, 0, 2, 1, 0, 2, 2, 1, 1, 0, 2, 1, 0, 1, 2],
    ),
    (
        "one file reaches EOF first",
        [b"short\n", b"long 1\nlong 2\nlong 3\nlong 4\n"],
        [0, 1, 0, 1, 0, 1, 1, 1],
    ),
    (
        "lines without final newline",
        [b"x1\nx2", b"y1\ny2", b"z1\nz2"],
        [0, 1, 2, 0, 1, 2, 0, 1, 2],
    ),
    (
        "long lines",
        [
            b"A" * 300 + b"\n" + b"a" * 200,
            b"B" * 250 + b"\n" + b"b" * 350,
        ],
        [0, 1, 1, 0, 0, 1],
    ),
    (
        "empty file among others",
        [b"first\nsecond\n", b"", b"third\n"],
        [0, 1, 2, 0, 1, 2, 0],
    ),
]


def register(name, contents, order, buffer_size):
    @suite.case(f"{name} (BUFFER_SIZE={buffer_size})")
    def test(c):
        interleave(c, contents, order, buffer_size)


for name, contents, order in CASES:
    for buffer_size in BUFFER_SIZES:
        register(name, contents, order, buffer_size)
