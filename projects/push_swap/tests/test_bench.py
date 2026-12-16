import re

from framework import TestSuite
from framework.result import AssertionFailure
from push_swap_helpers import (
    OPERATIONS,
    STRATEGIES,
    check_sorted,
    command_text,
    disorder,
    numbers_with_disorder,
    parse_operations,
    random_numbers,
    run,
    sort,
)

suite = TestSuite("--bench")

# The subject shows an example but no strict format, so only the information
# is checked. From the fastest class to the slowest.
CLASSES = [
    ("O(n log n)", r"n\s*\*?\s*log"),
    ("O(n sqrt(n))", r"n\s*\*?\s*(√|sqrt)|n\s*\^?\s*\(?(1\.5|3/2)"),
    ("O(n^2)", r"n\s*(\^|\*\*)?\s*(2|²)"),
]

N_LOG_N, N_SQRT_N, N_SQUARE = range(3)


def bench(c, numbers, flags=()):
    """Returns the command, the operations and the text of the benchmark."""

    args = [str(arg) for arg in ["--bench", *flags, *numbers]]
    command = command_text("push_swap", args)
    result = run(c, args)
    operations = parse_operations(command, result.stdout)
    check_sorted(command, numbers, operations)

    return command, operations, result.stderr.decode(errors="replace")


def find(command, text, pattern, what):
    match = re.search(pattern, text, re.IGNORECASE)

    if not match:
        raise AssertionFailure(f"{command}\nNo {what} in the benchmark:\n{text}")

    return match


def find_class(command, text):
    for index, (_, pattern) in enumerate(CLASSES):
        if re.search(pattern, text, re.IGNORECASE):
            return index

    raise AssertionFailure(f"{command}\nNo complexity class in the benchmark:\n{text}")


INPUTS = [
    ("subject example", [4, 67, 3, 87, 23]),
    ("sorted", [1, 2, 3, 4, 5]),
    ("reversed", [5, 4, 3, 2, 1]),
    ("1 mistake out of 3", [2, 1, 3]),
    ("2 mistakes out of 3", [3, 1, 2]),
    ("100 random numbers", random_numbers(1, 100)),
    ("500 random numbers", random_numbers(1, 500)),
    ("500 almost sorted numbers", numbers_with_disorder(1, 500, 0.05)),
]


def register(name, numbers):
    @suite.case(f"disorder: {name}")
    def test_disorder(c):
        command, _, text = bench(c, numbers)
        match = find(
            command, text, r"disorder\D*?(\d+\.\d\d)\s*%", "disorder (% with 2 decimals)"
        )
        expected = disorder(numbers) * 100

        # Accepts a rounded or a truncated value
        if abs(float(match[1]) - expected) > 0.0101:
            raise AssertionFailure(
                f"{command}\nWrong disorder\n"
                f"Expected: {expected:.2f}%\nActual:   {match[1]}%"
            )

    @suite.case(f"operation counts: {name}")
    def test_counts(c):
        for flag in STRATEGIES:
            command, operations, text = bench(c, numbers, [flag])
            total = int(find(command, text, r"total\D*(\d+)", "total")[1])
            wrong = []

            if total != len(operations):
                wrong.append(f"total: {total} instead of {len(operations)}")

            for operation in OPERATIONS:
                pattern = rf"\b{operation}\b[^\w\n]*(\d+)"
                count = int(find(command, text, pattern, f"{operation} count")[1])

                if count != operations.count(operation):
                    wrong.append(
                        f"{operation}: {count} instead of "
                        f"{operations.count(operation)}"
                    )

            if wrong:
                raise AssertionFailure("\n".join([command, "Wrong counts", *wrong]))


for name, numbers in INPUTS:
    register(name, numbers)


@suite.case("operations are the same with and without --bench")
def test_same_operations(c):
    numbers = random_numbers(2, 100)

    for flag in STRATEGIES:
        command, operations, _ = bench(c, numbers, [flag])

        if operations != sort(c, numbers, [flag]):
            raise AssertionFailure(f"{command}\n--bench changes the operations")


def register_strategy(flag, expected):
    name = flag.removeprefix("--")

    @suite.case(f"name and complexity class: {flag}")
    def test(c):
        command, _, text = bench(c, random_numbers(3, 100), [flag])
        find(command, text, rf"\b{name}\b", f"strategy name {name!r}")
        actual = find_class(command, text)

        if actual != expected:
            raise AssertionFailure(
                f"{command}\nWrong complexity class\n"
                f"Expected: {CLASSES[expected][0]}\n"
                f"Actual:   {CLASSES[actual][0]}"
            )


register_strategy("--simple", N_SQUARE)
register_strategy("--medium", N_SQRT_N)
register_strategy("--complex", N_LOG_N)


def register_adaptive(target, slowest):
    @suite.case(f"adaptive with disorder around {target}: {CLASSES[slowest][0]}")
    def test(c):
        command, _, text = bench(c, numbers_with_disorder(4, 100, target))
        find(command, text, r"\badaptive\b", "strategy name 'adaptive'")
        actual = find_class(command, text)

        # A faster class also respects the target
        if actual > slowest:
            raise AssertionFailure(
                f"{command}\nToo slow for this disorder\n"
                f"Expected: {CLASSES[slowest][0]}\n"
                f"Actual:   {CLASSES[actual][0]}"
            )

        return CLASSES[actual][0]


register_adaptive(0.1, N_SQUARE)
register_adaptive(0.35, N_SQRT_N)
register_adaptive(0.75, N_LOG_N)


@suite.case("1 number")
def test_one_number(c):
    command, _, text = bench(c, [42])

    if re.search(r"\bnan\b|\binf\b", text, re.IGNORECASE):
        raise AssertionFailure(f"{command}\nDivision by zero in the disorder:\n{text}")
