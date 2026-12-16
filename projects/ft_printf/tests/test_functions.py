import subprocess

from framework import TestSuite
from framework.result import AssertionFailure

suite = TestSuite("library content")

LIBRARY = "libftprintf.a"

ALLOWED = {"malloc", "free", "write"}

# The compiler can add calls to these by itself
COMPILER = {
    "memcpy",
    "memmove",
    "memset",
    "memcmp",
    "__stack_chk_fail",
    "_GLOBAL_OFFSET_TABLE_",
}


def read_symbols(c):
    """Returns {object: (defined symbols, undefined symbols)}."""

    result = subprocess.run(
        ["nm", "-g", "-P", LIBRARY],
        cwd=c.project_dir,
        capture_output=True,
        text=True,
    )

    if result.returncode != 0:
        raise RuntimeError(f"nm failed:\n{result.stderr}")

    objects = {}
    current = None

    for line in result.stdout.splitlines():
        # "libftprintf.a[ft_printf.o]:"
        if line.endswith("]:"):
            current = (set(), set())
            objects[line[line.index("[") + 1 : -2]] = current
            continue

        parts = line.split()

        if len(parts) >= 2 and current is not None:
            current[parts[1] in "Uwv"].add(parts[0])

    return objects


@suite.case("ft_printf is in libftprintf.a")
def test_defined(c):
    if not any("ft_printf" in defined for defined, _ in read_symbols(c).values()):
        raise AssertionFailure(f"{LIBRARY} does not define ft_printf")


@suite.case("only authorized external functions")
def test_external_functions(c):
    objects = read_symbols(c)
    owners = {
        symbol: name for name, (defined, _) in objects.items() for symbol in defined
    }

    # Only follows what ft_printf really uses: the rest of the libft has its
    # own rules
    pending = ["ft_printf"]
    visited = set()
    forbidden = set()

    while pending:
        symbol = pending.pop()

        if symbol in owners:
            name = owners[symbol]

            if name not in visited:
                visited.add(name)
                pending.extend(objects[name][1])
        elif symbol not in ALLOWED | COMPILER:
            forbidden.add(symbol)

    if forbidden:
        raise AssertionFailure(
            "ft_printf uses functions that are not authorized: "
            + ", ".join(sorted(forbidden))
        )
