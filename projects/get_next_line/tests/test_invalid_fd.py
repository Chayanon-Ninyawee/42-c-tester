from framework import TestSuite

suite = TestSuite("invalid fd")

BUFFER_SIZES = [1, 42]


def returns_null(c, buffer_size, setup, fd):
    test = c.include("string.h").cflag(f"-DBUFFER_SIZE={buffer_size}").code(f"""
        {setup}
        char *line = get_next_line({fd});

        TEST_VALUE("null", "%d", line == NULL);

        free(line);
        return 0;
    """)

    test.value("null").equals(
        "1",
        "get_next_line() should return NULL",
    )

    test.assert_now()


CASES = [
    ("negative fd", "", "-1"),
    ("very negative fd", "", "-2147483648"),
    ("fd that was never opened", "", "4242"),
    ("very large fd", "", "2147483647"),
    (
        "closed fd",
        """
        int fd = open(".", O_RDONLY);

        close(fd);
        """,
        "fd",
    ),
    (
        "directory",
        """
        int fd = open(".", O_RDONLY);
        """,
        "fd",
    ),
    (
        "write-only fd",
        """
        int fds[2];

        if (pipe(fds) < 0)
            return 1;
        """,
        "fds[1]",
    ),
]


def register(name, setup, fd, buffer_size):
    @suite.case(f"{name} (BUFFER_SIZE={buffer_size})")
    def test(c):
        returns_null(c, buffer_size, setup, fd)


for name, setup, fd in CASES:
    for buffer_size in BUFFER_SIZES:
        register(name, setup, fd, buffer_size)


@suite.case("valid file after an invalid fd")
def test_valid_after_invalid(c):
    test = c.include("string.h").cflag("-DBUFFER_SIZE=3").code("""
        char path[] = "/tmp/gnl_test_XXXXXX";
        int fd = mkstemp(path);

        if (fd < 0)
            return 1;

        write(fd, "hello\\n", 6);
        close(fd);
        fd = open(path, O_RDONLY);
        unlink(path);

        char *invalid = get_next_line(-1);
        char *line = get_next_line(fd);

        TEST_VALUE("invalid_null", "%d", invalid == NULL);
        TEST_VALUE("line_null", "%d", line == NULL);
        TEST_BUFFER("line", line, line ? strlen(line) : 0);

        free(invalid);
        free(line);
        close(fd);
        return 0;
    """)

    test.value("invalid_null").equals("1", "get_next_line(-1) should return NULL")
    test.value("line_null").equals("0", "Valid file returned NULL")
    test.buffer("line").equals(b"hello\n", "Valid file returned the wrong line")
    test.return_value().equals(0, "Could not create the test file")

    test.assert_now()
