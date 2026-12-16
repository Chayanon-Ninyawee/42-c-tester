import random

from framework import TestSuite
from printf_helpers import compare_grid, register_calls

suite = TestSuite("%x and %X")

for conversion in ("%x", "%X"):
    register_calls(
        suite,
        [
            (f"{conversion}: zero", (conversion, "0u")),
            (f"{conversion}: one digit", (conversion, "9u")),
            (f"{conversion}: one letter", (conversion, "10u")),
            (f"{conversion}: 15 and 16", (f"{conversion} {conversion}", "15u", "16u")),
            (
                f"{conversion}: every digit",
                (f"{conversion} {conversion}", "0x12345678u", "0x9abcdef0u"),
            ),
            (f"{conversion}: INT_MAX", (conversion, "(unsigned int)INT_MAX")),
            (f"{conversion}: UINT_MAX", (conversion, "UINT_MAX")),
            (
                f"{conversion}: negative argument",
                (f"{conversion} {conversion}", "-42", "INT_MIN"),
            ),
            (f"{conversion}: text around", (f"[{conversion}]", "0xdeadbeefu")),
        ],
    )


@suite.case("lowercase and uppercase together")
def test_both_cases(c):
    compare_grid(c, ["%x", "%X"], "unsigned int", ["0xabcdefu", "0xfedcbau"])


@suite.case("500 random numbers")
def test_random(c):
    rng = random.Random(42)
    values = [f"{rng.getrandbits(rng.randint(1, 32))}u" for _ in range(500)]
    compare_grid(c, ["%x", "%X"], "unsigned int", values)
