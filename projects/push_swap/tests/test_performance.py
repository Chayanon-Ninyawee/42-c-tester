from framework import TestSuite
from framework.result import AssertionFailure
from push_swap_helpers import random_numbers, sort

suite = TestSuite("performance")

RUNS = 30


def register(size, minimum, good, excellent):
    @suite.case(f"{size} random numbers: less than {minimum} operations")
    def test(c):
        counts = [len(sort(c, random_numbers(seed, size))) for seed in range(RUNS)]
        worst = max(counts)
        summary = f"worst {worst}, average {sum(counts) / RUNS:.0f}, {RUNS} runs"

        if worst >= minimum:
            raise AssertionFailure(f"Too many operations: {summary}")

        # The level is the one that every run reaches
        if worst < excellent:
            level = "excellent"
        elif worst < good:
            level = f"good, excellent is less than {excellent}"
        else:
            level = f"pass, good is less than {good}"

        return f"{level}: {summary}"


register(100, 2000, 1500, 700)
register(500, 12000, 8000, 5500)
