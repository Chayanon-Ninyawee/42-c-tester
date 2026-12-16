from framework import TestSuite
from printf_helpers import c_string, compare, register_calls

suite = TestSuite("%s")

register_calls(
    suite,
    [
        ("word", ("%s", '"hello"')),
        ("text around", ("[%s]", '"hello"')),
        ("empty string", ("%s", '""')),
        ("empty string with text around", ("[%s]", '""')),
        ("several strings", ("%s%s %s", '"a"', '""', '"bc"')),
        ("NULL", ("%s", "(char *)NULL")),
        ("NULL with text around", ("[%s] %s", "(char *)NULL", '"after"')),
        ("string containing conversions", ("%s", '"%d %s %% %"')),
        ("newlines and tabs", ("%s", '"\\n\\ta\\n"')),
        ("non-ascii bytes", ("%s", c_string("héllo 日本語"))),
    ],
)


@suite.case("long string (100000 characters)")
def test_long(c):
    compare(
        c,
        ("%s", "text"),
        ("[%s]", "text"),
        setup="""
static char text[100001];
memset(text, 'x', 100000);
""",
    )
