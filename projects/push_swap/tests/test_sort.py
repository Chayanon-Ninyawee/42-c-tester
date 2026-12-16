from itertools import permutations

from framework import TestSuite
from framework.result import AssertionFailure
from push_swap_helpers import INT_MAX, INT_MIN, STRATEGIES, random_numbers, sort

suite = TestSuite("sort")

# No option, then each strategy
MODES = [[], *([flag] for flag in STRATEGIES)]


def register_sorted(name, numbers):
    @suite.case(f"already sorted, no operation: {name}")
    def test(c):
        operations = sort(c, numbers)

        if operations:
            raise AssertionFailure(
                f"Expected: no operation\nActual:   {len(operations)} operations"
            )


register_sorted("1 number", [42])
register_sorted("2 numbers", [1, 2])
register_sorted("3 numbers", [-1, 0, 1])
register_sorted("INT_MIN 0 INT_MAX", [INT_MIN, 0, INT_MAX])
register_sorted("500 numbers", list(range(-250, 250)))


def register(name, inputs):
    for flags in MODES:

        def test(c, flags=flags):
            longest = max(len(sort(c, numbers, flags)) for numbers in inputs)
            return f"at most {longest} operations"

        suite.case(f"{name}, {' '.join(flags) or 'no option'}")(test)


for size in range(1, 6):
    register(
        f"every order of {size} number{'s' if size > 1 else ''}",
        [list(order) for order in permutations(range(size))],
    )

register(
    "INT_MIN and INT_MAX",
    [[INT_MAX, 0, INT_MIN], [INT_MIN, INT_MAX, -1], [INT_MAX, INT_MIN]],
)
register("negative numbers", [[-1, -5, -3, -2, -4], [-10, 10, -20, 20, 0]])
register("6 to 20 random numbers", [random_numbers(n, n) for n in range(6, 21)])
register("100 random numbers", [random_numbers(seed, 100) for seed in range(3)])
register("500 random numbers", [random_numbers(seed, 500) for seed in range(2)])
register("100 sorted numbers", [list(range(100))])
register("100 reversed numbers", [list(range(100, 0, -1))])
register(
    "100 almost sorted numbers",
    [
        [*range(1, 100), 0],
        [99, *range(99)],
        [1, 0, *range(2, 100)],
        [*range(50, 100), *range(50)],
    ],
)
