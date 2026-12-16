from framework import TestSuite
from printf_helpers import SIGNED, register_grids

suite = TestSuite("bonus: '+' flag")

# + is undefined behavior with c, s, p, u, x and X
register_grids(
    suite,
    SIGNED,
    ["%+{}", "[%+{}]", "%++{}", "%+5{}", "%+12{}", "%-+12{}", "%+012{}", "%+.0{}", "%+.5{}"],
)
