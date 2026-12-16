from framework import TestSuite
from printf_helpers import HEX, register_grids

suite = TestSuite("bonus: '#' flag")

# # is undefined behavior with c, s, p, d, i and u
register_grids(
    suite,
    HEX,
    ["%#{}", "[%#{}]", "%#10{}", "%-#10{}", "%#010{}", "%#.0{}", "%#.5{}", "%#12.5{}"],
)
