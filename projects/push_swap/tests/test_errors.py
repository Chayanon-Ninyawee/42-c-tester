from framework import TestSuite
from framework.result import AssertionFailure
from push_swap_helpers import (
    STRATEGIES,
    WRONG_ARGUMENTS,
    check_sorted,
    command_text,
    expect_error,
    parse_operations,
    run,
)

suite = TestSuite("arguments")


@suite.case("no argument: displays nothing")
def test_no_argument(c):
    result = run(c, [])

    if result.stdout or result.stderr:
        raise AssertionFailure(
            "./push_swap must display nothing\n"
            f"  stdout: {result.stdout!r}\n"
            f"  stderr: {result.stderr!r}"
        )


def register_error(name, args):
    @suite.case(f"error: {name}")
    def test(c):
        expect_error(c, args)


for name, args in WRONG_ARGUMENTS:
    register_error(name, args)

register_error("unknown option", ["--fast", "2", "1"])


@suite.case("error: with every option")
def test_error_options(c):
    for flags in [["--bench"], *([flag] for flag in STRATEGIES)]:
        expect_error(c, [*flags, "0", "one", "2"])
        expect_error(c, [*flags, "3", "2", "3"])
        expect_error(c, [*flags, "1", "2147483648"])


def register_choice(name, args, numbers):
    """The subject leaves these cases open: sorting the numbers and
    displaying an error are both accepted."""

    @suite.case(f"error or sorted: {name}")
    def test(c):
        result = run(c, args)

        if result.stderr == b"Error\n" and not result.stdout:
            return "error"

        try:
            check_output(args, numbers, result)
        except AssertionFailure as error:
            raise AssertionFailure(f"{error}\n(or the error 'Error\\n')") from None

        return "sorted"


def check_output(args, numbers, result):
    command = command_text("push_swap", args)
    check_sorted(command, numbers, parse_operations(command, result.stdout))


register_choice("numbers in one argument", ["3 1 2"], [3, 1, 2])
register_choice("numbers in several strings", ["3 1", "2", "5 4"], [3, 1, 2, 5, 4])
register_choice("plus sign", ["+3", "1", "+2"], [3, 1, 2])
register_choice("leading zeros", ["003", "1", "-02"], [3, 1, -2])
register_choice("-0", ["1", "-0"], [1, 0])
register_choice("spaces around a number", [" 3", "1 ", "2"], [3, 1, 2])
register_choice("empty string", [""], [])
register_choice("only spaces", ["   "], [])
register_choice("only a strategy", ["--simple"], [])
register_choice("only --bench", ["--bench"], [])
register_choice("strategy after the numbers", ["3", "1", "2", "--simple"], [3, 1, 2])
register_choice("two strategies", ["--simple", "--complex", "2", "1"], [2, 1])
register_choice("strategy before --bench", ["--simple", "--bench", "2", "1"], [2, 1])
