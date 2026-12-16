from framework import TestSuite
from printf_helpers import compare_grid, register_calls

suite = TestSuite("%c")

register_calls(
    suite,
    [
        ("letter", ("%c", "'a'")),
        ("text around", ("[%c]", "'z'")),
        ("several characters", ("%c%c%c %c", "'a'", "'b'", "'c'", "'d'")),
        ("percent character", ("%c", "'%'")),
        ("NUL byte", ("%c", "0")),
        ("NUL byte in the middle", ("a%cb%cc", "0", "0")),
        ("only NUL bytes", ("%c%c%c", "0", "0", "0")),
        ("converted to unsigned char", ("%c%c", "'A' + 256", "'0' - 256")),
    ],
)


@suite.case("every byte")
def test_every_byte(c):
    compare_grid(c, ["%c", " %c "], "int", [str(i) for i in range(-128, 256)])
