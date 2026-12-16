from framework import TestSuite
from printf_helpers import compare

suite = TestSuite("malloc fail")

# Upper bound on the number of failing allocations tried per case
MAX_FAILURES = 40

CASES = [
    ("%c", "'a'"),
    ("%s", '"hello"'),
    ("%s", "(char *)NULL"),
    ("%p", "(void *)0x7ffd1234"),
    ("%d", "-2147483647"),
    ("%i", "42"),
    ("%u", "UINT_MAX"),
    ("%x", "0xdeadbeefu"),
    ("%X", "0xdeadbeefu"),
    ("%d %s %x %p", "-42", '"hello"', "255u", "(void *)16"),
]


def register(call):
    @suite.case(f"no crash or leak: {', '.join(call)}")
    def test(c):
        # The subject does not say what to return, so only crashes, invalid
        # memory accesses and leaks are errors
        count = compare(c, call).malloc.actual_count

        for fail_at in range(min(count, MAX_FAILURES)):
            compare(c, call, fail_at=fail_at)


for call in CASES:
    register(call)
