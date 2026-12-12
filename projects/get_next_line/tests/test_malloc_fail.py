from framework import TestSuite, c_bytes
from gnl_helpers import OPEN_CONTENT, split_lines

suite = TestSuite("malloc fail")

BUFFER_SIZES = [1, 3, 42]

# Upper bound on the number of failing allocations tried per case
MAX_FAILURES = 40


def read_until_null(c, content, buffer_size, fail_at):
    """Reads until the first NULL. Lines before it must be correct."""

    expected = split_lines(content)

    test = (
        c.include("string.h")
        .function(OPEN_CONTENT)
        .cflag(f"-DBUFFER_SIZE={buffer_size}")
        .code(f"""
        unsigned char content[] = {{{c_bytes(content) or "0"}}};
        int fd = open_content(content, {len(content)});
        int count = 0;
        char *line;

        if (fd < 0)
            return 1;

        while (count <= {len(expected)} && (line = get_next_line(fd)) != NULL)
        {{
            char name[32];

            snprintf(name, sizeof(name), "line_%d", count);
            TEST_BUFFER(name, line, strlen(line));

            free(line);
            count++;
        }}

        TEST_VALUE("count", "%d", count);

        for (int i = count; i < {len(expected)}; i++)
        {{
            char name[32];

            snprintf(name, sizeof(name), "line_%d", i);
            TEST_BUFFER(name, "", 0);
        }}

        close(fd);
        return 0;
    """)
    )

    if fail_at is None:
        test.value("count").equals(
            str(len(expected)),
            "Wrong number of lines",
        )

        for i, line in enumerate(expected):
            test.buffer(f"line_{i}").equals(
                line,
                f"Call {i + 1} returned the wrong line",
            )
    else:
        test.malloc.fail_at(fail_at)

    test.return_value().equals(0, "Could not create the test file")

    test.assert_now()

    # With a failing malloc the first NULL can come at any call, so the
    # expected lines depend on the result and are checked here
    if fail_at is not None:
        count = int(test.values["count"])

        if count > len(expected):
            test.fail(
                f"Too many lines returned when malloc #{fail_at} fails\n"
                f"Expected: at most {len(expected)}\n"
                f"Actual:   {count}"
            )

        for i in range(min(count, len(expected))):
            actual = test.buffers[f"line_{i}"]

            if actual != expected[i]:
                test.fail(
                    f"Call {i + 1} returned the wrong line "
                    f"when malloc #{fail_at} fails\n"
                    f"Expected: {expected[i]!r}\n"
                    f"Actual:   {actual!r}"
                )

        test.assert_now()

    return test.malloc.actual_count


CONTENTS = [
    ("lines with newline", b"ab\ncd\nef\n"),
    ("last line without newline", b"first\nsecond"),
    ("long line", b"x" * 100 + b"\nend"),
]


def register(name, content, buffer_size):
    @suite.case(f"{name} (BUFFER_SIZE={buffer_size})")
    def test(c):
        count = read_until_null(c, content, buffer_size, None)

        for fail_at in range(min(count, MAX_FAILURES)):
            read_until_null(c, content, buffer_size, fail_at)


for name, content in CONTENTS:
    for buffer_size in BUFFER_SIZES:
        register(name, content, buffer_size)
