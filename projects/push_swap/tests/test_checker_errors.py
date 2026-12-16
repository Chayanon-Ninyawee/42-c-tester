from framework import TestSuite
from push_swap_helpers import WRONG_ARGUMENTS, expect_error

suite = TestSuite("checker errors")


def register(name, args, stdin):
    @suite.case(name)
    def test(c):
        expect_error(c, args, stdin=stdin)


for name, args in WRONG_ARGUMENTS:
    register(f"arguments: {name}", args, b"")

for name, stdin in [
    ("unknown operation", b"foo\n"),
    ("unknown operation after valid ones", b"sa\nra\nswap\n"),
    ("unknown operation before valid ones", b"swap\nsa\nra\n"),
    ("uppercase", b"SA\n"),
    ("space before", b" sa\n"),
    ("space after", b"sa \n"),
    ("too short", b"s\n"),
    ("too long", b"rrrr\n"),
    ("starts like an operation", b"sab\n"),
    ("two operations on a line", b"sa ra\n"),
    ("operations without newline between them", b"sara\n"),
    ("empty line", b"\n"),
    ("empty line between operations", b"sa\n\nsa\n"),
    ("long line", b"sa" * 5000 + b"\n"),
]:
    register(f"operations: {name}", ["2", "1", "3"], stdin)
