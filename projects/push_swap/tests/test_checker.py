import os
import random
import subprocess

from framework import TestSuite
from framework.result import AssertionFailure
from push_swap_helpers import OPERATIONS, command_text, execute, run, shorten

suite = TestSuite("checker")


def check(c, numbers, operations):
    a, b = execute(numbers, operations)
    expected = b"OK\n" if a == sorted(a) and not b else b"KO\n"
    stdin = "".join(f"{operation}\n" for operation in operations).encode()
    result = run(c, numbers, stdin=stdin)

    if result.stdout != expected or result.stderr:
        raise AssertionFailure(
            f"{command_text('checker', [str(n) for n in numbers])}\n"
            f"  operations: {shorten(' '.join(operations)) or 'none'}\n"
            f"  a: {shorten(str(a))}\n"
            f"  b: {shorten(str(b))}\n"
            f"Expected: {expected.decode()!r} on stdout\n"
            f"  stdout: {result.stdout!r}\n"
            f"  stderr: {shorten(repr(result.stderr.decode(errors='replace')))}"
        )

    return expected.decode().strip()


@suite.case("no argument: stops without waiting for operations")
def test_no_argument(c):
    # Nothing is written and the pipe stays open: reading would block
    read_end, write_end = os.pipe()

    try:
        result = subprocess.run(
            [str(c.project_dir / "checker")],
            stdin=read_end,
            capture_output=True,
            timeout=5,
        )
    except subprocess.TimeoutExpired:
        raise AssertionFailure("./checker is waiting for operations") from None
    finally:
        os.close(read_end)
        os.close(write_end)

    if result.stdout or result.stderr:
        raise AssertionFailure(
            "./checker must display nothing\n"
            f"  stdout: {result.stdout!r}\n"
            f"  stderr: {result.stderr!r}"
        )


def register(name, numbers, operations, verdict):
    @suite.case(f"{verdict}: {name}")
    def test(c):
        # Protects the test itself
        assert check(c, numbers, operations.split()) == verdict


register("subject example", [3, 2, 1, 0], "rra pb sa rra pa", "OK")
register("subject example", [3, 2, 1, 0], "sa rra pb", "KO")
register("1 number, no operation", [42], "", "OK")
register("sorted, no operation", [1, 2, 3], "", "OK")
register("not sorted, no operation", [3, 2, 1], "", "KO")
register("stack a is sorted but b is not empty", [1, 2, 3], "pb", "KO")
register("stack a is empty", [1, 2], "pb pb", "KO")
register("INT_MIN and INT_MAX", [2147483647, -2147483648], "sa", "OK")
register("pa with an empty stack b", [1, 2, 3], "pa pa", "OK")
register("pb with an empty stack a", [1], "pb pb pa", "OK")
register("operations on an empty stack b", [1, 2], "sb rb rrb", "OK")
register("operations on a single number", [1], "sa ra rra ss rr rrr", "OK")


def solved_input(size, operations):
    """Returns numbers that the operations sort exactly."""

    order, left = execute(range(size), operations)
    assert not left
    numbers = [0] * size

    for value, position in enumerate(order):
        numbers[position] = value

    return numbers


def random_operations(rng, count):
    operations = [rng.choice(OPERATIONS) for _ in range(count)]

    # Empties stack b
    return operations + ["pa"] * count


def register_operation(operation):
    @suite.case(f"operation {operation}")
    def test(c):
        for size in (2, 3, 4, 7):
            # Both stacks have numbers when the operation is used
            operations = ["pb"] * (size // 2) + [operation] + ["pa"] * size
            numbers = solved_input(size, operations)
            check(c, numbers, operations)
            numbers[0], numbers[-1] = numbers[-1], numbers[0]
            check(c, numbers, operations)


for operation in OPERATIONS:
    register_operation(operation)


def register_random(size, count, runs):
    @suite.case(f"{size} numbers, {count} random operations")
    def test(c):
        for seed in range(runs):
            rng = random.Random(seed)
            operations = random_operations(rng, count)
            numbers = solved_input(size, operations)
            check(c, numbers, operations)

            # One swap away from the solution
            i, j = rng.sample(range(size), 2)
            numbers[i], numbers[j] = numbers[j], numbers[i]
            check(c, numbers, operations)


register_random(5, 10, 20)
register_random(20, 100, 20)
register_random(500, 5000, 3)
