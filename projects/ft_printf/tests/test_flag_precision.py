from framework import TestSuite
from printf_helpers import NUMBERS, STRING, compare, register_grids

suite = TestSuite("bonus: precision")

# The precision is undefined behavior with c and p
register_grids(
    suite,
    {**STRING, **NUMBERS},
    [
        "%.{}",
        "%.0{}",
        "%.1{}",
        "%.3{}",
        "%.5{}",
        "%.6{}",
        "%.10{}",
        "%.11{}",
        "%.42{}",
        "[%.20{}]",
    ],
)


@suite.case("%.3s does not read past the precision")
def test_unterminated(c):
    # With a precision the string does not need a final NUL. Here the next
    # byte is not readable, so reading it crashes.
    compare(
        c,
        ("%.3s", "text"),
        ("%5.2s", "text"),
        setup="""
long page = sysconf(_SC_PAGESIZE);
char *pages = mmap(NULL, page * 2, PROT_READ | PROT_WRITE,
    MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);

if (pages == MAP_FAILED || mprotect(pages + page, page, PROT_NONE) < 0)
    return 1;

char *text = pages + page - 3;
memcpy(text, "abc", 3);
""",
    )
