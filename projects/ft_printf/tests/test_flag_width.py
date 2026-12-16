from framework import TestSuite
from printf_helpers import CHAR, NUMBERS, POINTER, STRING, register_grids

suite = TestSuite("bonus: field width")

register_grids(
    suite,
    {**CHAR, **STRING, **POINTER, **NUMBERS},
    ["%1{}", "%2{}", "%5{}", "%10{}", "%11{}", "%12{}", "%42{}", "[%20{}]", "%1000{}"],
)
