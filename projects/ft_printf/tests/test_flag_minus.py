from framework import TestSuite
from printf_helpers import CHAR, NUMBERS, POINTER, STRING, register_grids

suite = TestSuite("bonus: '-' flag")

register_grids(
    suite,
    {**CHAR, **STRING, **POINTER, **NUMBERS},
    ["%-{}", "%-1{}", "%-5{}", "%-10{}", "%-11{}", "%-42{}", "[%-20{}]", "%--12{}"],
)
