import random

from framework import TestSuite
from printf_helpers import compare_grid, register_calls

suite = TestSuite("%u")

register_calls(
    suite,
    [
        ("zero", ("%u", "0u")),
        ("positive", ("%u", "42u")),
        ("INT_MAX", ("%u", "(unsigned int)INT_MAX")),
        ("larger than INT_MAX", ("%u", "2147483648u")),
        ("UINT_MAX", ("%u", "UINT_MAX")),
        ("negative argument", ("%u %u", "-1", "INT_MIN")),
        ("text around", ("[%u]", "7u")),
        ("several numbers", ("%u%u %u", "1u", "0u", "4294967290u")),
    ],
)


@suite.case("around powers of ten")
def test_powers(c):
    values = [f"{10**p + offset}u" for p in range(10) for offset in (-1, 0, 1)]
    compare_grid(c, ["%u"], "unsigned int", values)


@suite.case("500 random numbers")
def test_random(c):
    rng = random.Random(42)
    values = [f"{rng.getrandbits(rng.randint(1, 32))}u" for _ in range(500)]
    compare_grid(c, ["%u"], "unsigned int", values)
