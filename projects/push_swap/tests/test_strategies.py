from framework import TestSuite
from framework.result import AssertionFailure
from push_swap_helpers import numbers_with_disorder, random_numbers, sort

suite = TestSuite("strategies")

SEEDS = range(3)


@suite.case("--adaptive is the default")
def test_default(c):
    for target in (0.1, 0.35, 0.75):
        numbers = numbers_with_disorder(1, 100, target)

        if sort(c, numbers) != sort(c, numbers, ["--adaptive"]):
            raise AssertionFailure(
                "The operations are not the same with and without --adaptive "
                f"(100 numbers, disorder around {target})"
            )


@suite.case("--simple, --medium and --complex are different")
def test_distinct(c):
    numbers = random_numbers(1, 200)
    flags = ["--simple", "--medium", "--complex"]
    results = [sort(c, numbers, [flag]) for flag in flags]

    for i in range(len(flags)):
        for j in range(i):
            if results[i] == results[j]:
                raise AssertionFailure(
                    f"{flags[j]} and {flags[i]} give the same operations for "
                    "200 random numbers"
                )


def register_growth(name, flags, make_numbers, sizes, limit, allowed):
    """Checks a complexity class by measuring how many times more operations
    the large size needs. The limit is half way (on a log scale) to the next
    class, so constant factors do not matter."""

    @suite.case(f"{name}: grows like {allowed}")
    def test(c):
        small, large = (
            sum(len(sort(c, make_numbers(seed, size), flags)) for seed in SEEDS)
            / len(SEEDS)
            for size in sizes
        )
        ratio = large / max(small, 1)
        summary = (
            f"{small:.0f} operations for {sizes[0]} numbers, "
            f"{large:.0f} for {sizes[1]}: x{ratio:.0f}"
        )

        if ratio > limit:
            raise AssertionFailure(
                f"Too many operations for {allowed}\n{summary}, at most x{limit}"
            )

        return summary


def with_disorder(target):
    return lambda seed, size: numbers_with_disorder(seed, size, target)


# 100 -> 1600 numbers: n log n gives x26, n sqrt(n) x64 and n^2 x256.
# 50 -> 400 numbers: n^2 gives x64 and n^3 x512. The size is smaller because
# an O(n^2) program can be slow.
N_LOG_N = ((100, 1600), 40, "O(n log n)")
N_SQRT_N = ((100, 1600), 128, "O(n sqrt(n))")
N_SQUARE = ((50, 400), 181, "O(n^2)")

register_growth("--simple", ["--simple"], random_numbers, *N_SQUARE)
register_growth("--medium", ["--medium"], random_numbers, *N_SQRT_N)
register_growth("--complex", ["--complex"], random_numbers, *N_LOG_N)
register_growth("--adaptive, disorder 0.1", [], with_disorder(0.1), *N_SQUARE)
register_growth("--adaptive, disorder 0.35", [], with_disorder(0.35), *N_SQRT_N)
register_growth("--adaptive, disorder 0.75", [], with_disorder(0.75), *N_LOG_N)
