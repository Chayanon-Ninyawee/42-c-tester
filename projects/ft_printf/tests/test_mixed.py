import random

from framework import TestSuite
from printf_helpers import c_string, compare, register_calls

suite = TestSuite("mixed conversions")

ALL = ("%c %s %p %d %i %u %x %X %%",)
ALL_ARGS = (
    "'A'",
    '"text"',
    "(void *)0x7ffd1234",
    "-42",
    "42",
    "4294967295u",
    "0xbeefu",
    "0xbeefu",
)

register_calls(
    suite,
    [
        ("every conversion", (*ALL, *ALL_ARGS)),
        (
            "every conversion, no separator",
            ("%c%s%p%d%i%u%x%X%%", *ALL_ARGS),
        ),
        (
            "every conversion with zero and NULL",
            (
                *ALL,
                "0",
                "(char *)NULL",
                "(void *)NULL",
                "0",
                "0",
                "0u",
                "0u",
                "0u",
            ),
        ),
        (
            "pointers between int arguments",
            (
                "%d %p %d %s %d %p",
                "INT_MIN",
                "(void *)ULONG_MAX",
                "-1",
                '"s"',
                "INT_MAX",
                "(void *)1",
            ),
        ),
        (
            "20 arguments",
            ("%d " * 20, *[str(i * 111 - 1000) for i in range(20)]),
        ),
        (
            "several calls in a row",
            ("%d", "1"),
            ("%s", '"two"'),
            ("no conversion",),
            ("%x %c", "3u", "'4'"),
            ("%d", "1"),
        ),
    ],
)


@suite.case("50 random formats")
def test_random(c):
    rng = random.Random(42)

    makers = {
        "%c": lambda: f"'{rng.choice('abcXYZ019')}'",
        "%s": lambda: rng.choice(
            ['""', '"word"', "(char *)NULL", c_string("two words\n")]
        ),
        "%p": lambda: f"(void *){rng.getrandbits(rng.randint(1, 64))}ul",
        "%d": lambda: str(rng.randint(-(2**31) + 1, 2**31 - 1)),
        "%i": lambda: str(rng.randint(-1000, 1000)),
        "%u": lambda: f"{rng.getrandbits(32)}u",
        "%x": lambda: f"{rng.getrandbits(32)}u",
        "%X": lambda: f"{rng.getrandbits(32)}u",
        "%%": None,
    }

    calls = []

    for _ in range(50):
        fmt = ""
        args = []

        for _ in range(rng.randint(1, 10)):
            conversion = rng.choice(list(makers))
            fmt += rng.choice(["", " ", "a", "42", "\n", "d"]) + conversion

            if makers[conversion]:
                args.append(makers[conversion]())

        calls.append((fmt, *args))

    compare(c, *calls)
