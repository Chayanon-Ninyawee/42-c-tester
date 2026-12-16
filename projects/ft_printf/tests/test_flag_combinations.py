from itertools import combinations

from framework import TestSuite
from printf_helpers import (
    CHAR,
    HEX,
    POINTER,
    SIGNED,
    STRING,
    UNSIGNED,
    compare,
    register_grids,
)

suite = TestSuite("bonus: every combination of flags")

WIDTHS = ["", "1", "5", "12", "20"]
PRECISIONS = ["", ".", ".0", ".1", ".5", ".15"]


def build_formats(flags, precisions):
    """Every subset of flags, in both orders, with every width/precision."""

    prefixes = []

    for count in range(len(flags) + 1):
        for subset in combinations(flags, count):
            for prefix in ("".join(subset), "".join(reversed(subset))):
                if prefix not in prefixes:
                    prefixes.append(prefix)

    return [
        f"%{prefix}{width}{precision}{{}}"
        for prefix in prefixes
        for width in WIDTHS
        for precision in precisions
    ]


# Only the flags that are defined for each conversion: the others are
# undefined behavior
register_grids(suite, SIGNED, build_formats("-0+ ", PRECISIONS))
register_grids(suite, UNSIGNED, build_formats("-0", PRECISIONS))
register_grids(suite, HEX, build_formats("-0#", PRECISIONS))
register_grids(suite, STRING, build_formats("-", PRECISIONS))
register_grids(suite, CHAR, build_formats("-", [""]))
register_grids(suite, POINTER, build_formats("-", [""]))


@suite.case("flags do not leak into the next conversion")
def test_reset(c):
    compare(
        c,
        ("%-10d|%d|%05d|%d|%+d|%d", "1", "2", "3", "4", "5", "6"),
        ("%#x|%x|%.5d|%d|% d|%d", "255u", "255u", "3", "4", "5", "6"),
        ("%10s|%s|%.2s|%s|%-5c|%c", '"a"', '"b"', '"cde"', '"fgh"', "'i'", "'j'"),
        ("%d", "42"),
    )


@suite.case("mixed conversions with text")
def test_mixed(c):
    compare(
        c,
        (
            "a%-5cb%10sc%-20pd%+05de% if%08ug%#xh%#Xi%%j",
            "'A'",
            '"text"',
            "(void *)0x7ffd1234",
            "42",
            "-42",
            "42u",
            "0xbeefu",
            "0xbeefu",
        ),
    )
