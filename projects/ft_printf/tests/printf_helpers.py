"""Helpers shared by the ft_printf tests.

Every check calls the original printf() (through snprintf) and ft_printf()
with the same arguments, in the same program, and compares both the output
and the return value.
"""

# Mismatches reported per test; the others are only counted
MAX_REPORTS = 5

# CHECK() reports a mismatch under its index, so the Python side can tell
# which call was wrong
CHECK = f"""
#include <limits.h>
#include <string.h>
#include <sys/mman.h>

#define OUTPUT_SIZE (1 << 18)

static char g_expected[OUTPUT_SIZE];
static char g_actual[OUTPUT_SIZE];
static int g_output_fd = -1;
static int g_mismatches = 0;

/* Sends everything written to stdout to a temporary file */
static int capture_stdout(void)
{{
    char path[] = "/tmp/ft_printf_test_XXXXXX";

    g_output_fd = mkstemp(path);

    if (g_output_fd < 0)
        return -1;

    unlink(path);
    return dup2(g_output_fd, 1);
}}

static void reset_output(void)
{{
    if (ftruncate(g_output_fd, 0) < 0 || lseek(g_output_fd, 0, SEEK_SET) < 0)
        exit(101);
}}

static void compare_output(int index, int expected, int actual)
{{
    char name[32];
    off_t end;
    ssize_t size;

    fflush(stdout);
    end = lseek(g_output_fd, 0, SEEK_END);
    size = pread(g_output_fd, g_actual, OUTPUT_SIZE, 0);

    if (expected < 0 || expected >= OUTPUT_SIZE || size < 0)
        exit(101);

    if (actual == expected && end == expected
        && memcmp(g_expected, g_actual, expected) == 0)
        return;

    if (g_mismatches++ >= {MAX_REPORTS})
        return;

    snprintf(name, sizeof(name), "index_%d", g_mismatches);
    TEST_VALUE(name, "%d", index);
    snprintf(name, sizeof(name), "expected_return_%d", g_mismatches);
    TEST_VALUE(name, "%d", expected);
    snprintf(name, sizeof(name), "actual_return_%d", g_mismatches);
    TEST_VALUE(name, "%d", actual);
    snprintf(name, sizeof(name), "expected_%d", g_mismatches);
    TEST_BUFFER(name, g_expected, (size_t)expected);
    snprintf(name, sizeof(name), "actual_%d", g_mismatches);
    TEST_BUFFER(name, g_actual, (size_t)size);
}}

#define CHECK(index, ...) do {{ \\
    int __expected = snprintf(g_expected, OUTPUT_SIZE, __VA_ARGS__); \\
    int __actual; \\
    reset_output(); \\
    __actual = ft_printf(__VA_ARGS__); \\
    compare_output((index), __expected, __actual); \\
}} while (0)
"""


def c_string(text):
    """Returns text (str or bytes) as a C string literal."""

    data = text.encode() if isinstance(text, str) else text
    result = ""

    for byte in data:
        char = chr(byte)

        if char in '"\\?':
            result += "\\" + char
        elif 32 <= byte < 127:
            result += char
        elif char == "\n":
            result += "\\n"
        elif char == "\t":
            result += "\\t"
        else:
            # Always three digits: cannot absorb the next character
            result += f"\\{byte:03o}"

    return f'"{result}"'


def shorten(text, limit=200):
    if len(text) <= limit:
        return text

    return f"{text[:limit]}... ({len(text)} characters)"


def run_checks(c, code, describe, *, fail_at=None):
    """Runs C code made of CHECK() calls.

    describe(index) returns the source of the call checked with that index.
    With fail_at, malloc fails and the output is not compared: ft_printf
    only has to survive.
    """

    test = c.include("ft_printf.h").function(CHECK).code(f"""
if (capture_stdout() < 0)
    return 1;

{code}

TEST_VALUE("mismatches", "%d", g_mismatches);
return 0;
""")

    if fail_at is not None:
        test.malloc.fail_at(fail_at)

    test.return_value().equals(0, "Could not capture stdout")
    test.assert_now()

    if fail_at is not None:
        return test

    mismatches = int(test.values["mismatches"])

    for i in range(1, min(mismatches, MAX_REPORTS) + 1):
        call = describe(int(test.values[f"index_{i}"]))
        expected = test.buffers[f"expected_{i}"]
        actual = test.buffers[f"actual_{i}"]
        expected_return = test.values[f"expected_return_{i}"]
        actual_return = test.values[f"actual_return_{i}"]
        lines = [shorten(call)]

        if expected != actual:
            lines.append(f"  Expected output: {shorten(repr(expected))}")
            lines.append(f"  Actual output:   {shorten(repr(actual))}")

        if expected_return != actual_return:
            lines.append(f"  Expected return: {expected_return}")
            lines.append(f"  Actual return:   {actual_return}")

        test.fail("\n".join(lines))

    if mismatches > MAX_REPORTS:
        test.fail(f"... and {mismatches - MAX_REPORTS} more wrong calls")

    test.assert_now()

    return test


def call_source(fmt, args):
    return f"ft_printf({', '.join([c_string(fmt), *args])})"


def compare(c, *calls, setup="", cleanup="", fail_at=None):
    """Checks one or more calls, run one after the other.

    Each call is a tuple: the format followed by its arguments, written as
    C expressions.
    """

    code = [setup]

    for index, (fmt, *args) in enumerate(calls):
        code.append(f"CHECK({', '.join([str(index), c_string(fmt), *args])});")

    code.append(cleanup)

    return run_checks(
        c,
        "\n".join(code),
        lambda index: call_source(calls[index][0], calls[index][1:]),
        fail_at=fail_at,
    )


def compare_grid(c, formats, c_type, values):
    """Checks every format with every value, in a single program."""

    format_list = ", ".join(c_string(fmt) for fmt in formats)
    value_list = ", ".join(values)

    code = f"""
const char *formats[] = {{{format_list}}};
{c_type} values[] = {{{value_list}}};

for (int f = 0; f < {len(formats)}; f++)
    for (int v = 0; v < {len(values)}; v++)
        CHECK(f * {len(values)} + v, formats[f], values[v]);
"""

    def describe(index):
        fmt = formats[index // len(values)]
        return call_source(fmt, [values[index % len(values)]])

    return run_checks(c, code, describe)


def register_calls(suite, cases):
    """Registers one test per (name, call, call, ...) tuple."""

    for name, *calls in cases:

        def test(c, calls=calls):
            compare(c, *calls)

        suite.case(name)(test)


def register_grids(suite, conversions, formats):
    """Registers one test per conversion, for formats such as "%5{}".

    conversions: {conversion: (C type, values)}
    """

    for conversion, (c_type, values) in conversions.items():

        def test(c, conversion=conversion, c_type=c_type, values=values):
            compare_grid(
                c,
                [fmt.format(conversion) for fmt in formats],
                c_type,
                values,
            )

        suite.case(f"%{conversion}")(test)


INT_VALUES = ["0", "1", "-1", "7", "42", "-42", "12345", "-12345", "INT_MAX", "INT_MIN"]
UNSIGNED_VALUES = ["0", "1", "9", "16", "42", "255", "12345", "2147483648u", "UINT_MAX"]
STRING_VALUES = ['""', '"a"', '"hello"', '"hello world, 42"', "NULL"]
POINTER_VALUES = [
    "NULL",
    "(void *)1",
    "(void *)16",
    "(void *)0xdeadbeef",
    "(void *)LONG_MAX",
    "(void *)ULONG_MAX",
]
CHAR_VALUES = ["'a'", "'0'", "' '", "'%'", "0"]

SIGNED = {"d": ("int", INT_VALUES), "i": ("int", INT_VALUES)}
UNSIGNED = {"u": ("unsigned int", UNSIGNED_VALUES)}
HEX = {
    "x": ("unsigned int", UNSIGNED_VALUES),
    "X": ("unsigned int", UNSIGNED_VALUES),
}
NUMBERS = {**SIGNED, **UNSIGNED, **HEX}
STRING = {"s": ("char *", STRING_VALUES)}
POINTER = {"p": ("void *", POINTER_VALUES)}
CHAR = {"c": ("int", CHAR_VALUES)}
