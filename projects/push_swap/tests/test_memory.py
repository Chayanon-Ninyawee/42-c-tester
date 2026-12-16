from framework import TestSuite
from push_swap_helpers import (
    STRATEGIES,
    WRONG_ARGUMENTS,
    program_name,
    random_numbers,
    run_malloc_failures,
    run_sanitized,
)

suite = TestSuite("memory (AddressSanitizer)")

# Upper bound on the number of failing allocations tried per case
MAX_FAILURES = 60

OPERATIONS = b"pb\npb\nsa\nss\nrr\nrrr\nra\nrb\nrra\nrrb\nsb\npa\npa\n"


def modes(c):
    """Options to test: only push_swap has some."""

    if program_name(c) == "checker":
        return [[]]

    return [[], *([flag] for flag in STRATEGIES), ["--bench"]]


@suite.case("no argument")
def test_no_argument(c):
    run_sanitized(c, [])


@suite.case("wrong arguments")
def test_errors(c):
    for _, args in WRONG_ARGUMENTS:
        run_sanitized(c, args, stdin=OPERATIONS)


def register(size):
    @suite.case(f"{size} random number{'s' if size > 1 else ''}")
    def test(c):
        for flags in modes(c):
            run_sanitized(c, [*flags, *random_numbers(size, size)], stdin=OPERATIONS)


for size in (1, 2, 3, 5, 100, 500):
    register(size)


def register_failures(name, args):
    @suite.case(f"malloc failures: {name}")
    def test(c):
        # The subject does not say what to display, so only crashes, invalid
        # memory accesses and leaks are errors
        tried = 0

        for flags in modes(c):
            tried += run_malloc_failures(
                c, [*flags, *args], MAX_FAILURES, stdin=OPERATIONS
            )

        return f"{tried} failures tried"


register_failures("5 numbers", ["4", "67", "3", "87", "23"])
register_failures("30 numbers", [str(n) for n in random_numbers(30, 30)])
register_failures("wrong arguments", ["4", "67", "3", "one"])
