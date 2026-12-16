from framework import TestSuite
from printf_helpers import POINTER_VALUES, compare, compare_grid, register_calls

suite = TestSuite("%p")

register_calls(
    suite,
    [
        ("NULL", ("%p", "(void *)NULL")),
        ("NULL with text around", ("[%p]", "(void *)NULL")),
        ("smallest address", ("%p", "(void *)1")),
        ("one digit and two digits", ("%p %p", "(void *)15", "(void *)16")),
        ("every hexadecimal digit", ("%p", "(void *)0x123456789abcdef0")),
        ("larger than an unsigned int", ("%p", "(void *)0x100000000")),
        ("LONG_MIN and LONG_MAX", ("%p %p", "(void *)LONG_MIN", "(void *)LONG_MAX")),
        ("ULONG_MAX", ("%p", "(void *)ULONG_MAX")),
    ],
)


@suite.case("stack, heap, static and function addresses")
def test_real_addresses(c):
    compare(
        c,
        ("%p", "(void *)&local"),
        ("%p", "heap"),
        ("%p", "(void *)g_expected"),
        ("%p", "(void *)ft_printf"),
        ("%p%p", "(void *)&local", "heap"),
        cleanup="free(heap);",
        setup="""
int local = 0;
void *heap = malloc(1);
""",
    )


@suite.case("values between powers of 16")
def test_powers(c):
    values = []

    for shift in range(0, 64, 4):
        for digit in (1, 9, 10, 15):
            values.append(f"(void *){hex(digit << shift)}ul")
            values.append(f"(void *){hex((digit << shift) - 1)}ul")

    compare_grid(c, ["%p"], "void *", POINTER_VALUES + values)
