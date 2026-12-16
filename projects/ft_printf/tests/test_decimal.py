import random

from framework import TestSuite
from printf_helpers import compare_grid, register_calls

suite = TestSuite("%d and %i")

for conversion in ("%d", "%i"):
    register_calls(
        suite,
        [
            (f"{conversion}: zero", (conversion, "0")),
            (f"{conversion}: positive", (conversion, "42")),
            (f"{conversion}: negative", (conversion, "-42")),
            (f"{conversion}: INT_MAX", (conversion, "INT_MAX")),
            (f"{conversion}: INT_MIN", (conversion, "INT_MIN")),
            (f"{conversion}: text around", (f"[{conversion}]", "-7")),
            (
                f"{conversion}: several numbers",
                (f"{conversion}{conversion} {conversion}", "1", "-2", "0"),
            ),
        ],
    )


@suite.case("around powers of ten")
def test_powers(c):
    values = []

    for power in range(10):
        for offset in (-1, 0, 1):
            values.append(str(10**power + offset))
            values.append(str(-(10**power) + offset))

    compare_grid(c, ["%d", "%i"], "int", values)


@suite.case("500 random numbers")
def test_random(c):
    rng = random.Random(42)
    # INT_MIN cannot be written as a plain int literal
    values = [
        str(rng.randint(-(2 ** rng.randint(1, 31)) + 1, 2 ** rng.randint(1, 31) - 1))
        for _ in range(500)
    ]
    compare_grid(c, ["%d", "%i"], "int", values)
