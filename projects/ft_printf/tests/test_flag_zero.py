from framework import TestSuite
from printf_helpers import NUMBERS, register_grids

suite = TestSuite("bonus: '0' flag")

# 0 is undefined behavior with c, s and p
register_grids(
    suite,
    NUMBERS,
    ["%0{}", "%01{}", "%05{}", "%010{}", "%011{}", "%042{}", "[%020{}]", "%0012{}"],
)
