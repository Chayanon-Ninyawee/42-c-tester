"""Helpers shared by the push_swap and checker tests.

The stacks are simulated here, so no checker binary is needed.
"""

import atexit
import os
import random
import re
import shutil
import subprocess
import tempfile
import threading
from collections import deque
from pathlib import Path

from framework.result import AssertionFailure

INT_MIN = -(2**31)
INT_MAX = 2**31 - 1

TIMEOUT = 10

STRATEGIES = ["--simple", "--medium", "--complex", "--adaptive"]

OPERATIONS = ["sa", "sb", "ss", "pa", "pb", "ra", "rb", "rr", "rra", "rrb", "rrr"]

SANITIZER_EXIT_CODE = 99


def program_name(c):
    return "checker" if c.project.name == "push_swap_bonus" else "push_swap"


def shorten(text, limit=200):
    if len(text) <= limit:
        return text

    return f"{text[:limit]}... ({len(text)} characters)"


def command_text(name, args):
    words = [arg if re.fullmatch(r"[\w+.,-]+", arg) else repr(arg) for arg in args]

    return shorten(" ".join([f"./{name}", *words]))


def run(c, args, *, stdin=b"", name=None, directory=None, env=None):
    """Runs the program. Crashes, timeouts and sanitizer errors are failures."""

    name = name or program_name(c)
    executable = (directory or c.project_dir) / name
    args = [str(arg) for arg in args]
    command = command_text(name, args)

    if not executable.is_file():
        raise AssertionFailure(f"{name} does not exist at the root of the project")

    try:
        result = subprocess.run(
            [str(executable), *args],
            input=stdin,
            capture_output=True,
            cwd=c.project_dir,
            timeout=TIMEOUT,
            env={**os.environ, **(env or {})},
        )
    except subprocess.TimeoutExpired:
        raise AssertionFailure(
            f"{command}\nStill running after {TIMEOUT} seconds"
        ) from None

    if result.returncode < 0:
        raise AssertionFailure(f"{command}\nCrashed (signal {-result.returncode})")

    if result.returncode == SANITIZER_EXIT_CODE and b"Sanitizer" in result.stderr:
        report = result.stderr.decode(errors="replace")
        raise AssertionFailure(f"{command}\n{report[:3000]}")

    return result


# ------------------------------------------------------------
# Stacks
# ------------------------------------------------------------


def execute(numbers, operations):
    """Returns the stacks (a, b) after the operations. Index 0 is the top."""

    a = deque(numbers)
    b = deque()

    for operation in operations:
        if operation == "pa":
            if b:
                a.appendleft(b.popleft())
        elif operation == "pb":
            if a:
                b.appendleft(a.popleft())
        else:
            # The last letter is the stack; a repeated letter means both
            for stack, letter in ((a, "a"), (b, "b")):
                if operation[-1] not in (letter, operation[0]):
                    continue

                if operation[0] == "s":
                    if len(stack) > 1:
                        stack[0], stack[1] = stack[1], stack[0]
                elif len(operation) == 3:
                    stack.rotate(1)
                else:
                    stack.rotate(-1)

    return list(a), list(b)


def parse_operations(command, stdout):
    text = stdout.decode(errors="replace")

    if text and not text.endswith("\n"):
        raise AssertionFailure(
            f"{command}\nThe last operation is not followed by a newline: "
            f"{text[-20:]!r}"
        )

    operations = text.split("\n")[:-1]

    for index, operation in enumerate(operations, start=1):
        if operation not in OPERATIONS:
            raise AssertionFailure(
                f"{command}\nLine {index} of the output is not an operation: "
                f"{shorten(repr(operation))}"
            )

    return operations


def check_sorted(command, numbers, operations):
    a, b = execute(numbers, operations)

    if b:
        raise AssertionFailure(
            f"{command}\nStack b is not empty after the {len(operations)} operations\n"
            f"  a: {shorten(str(a))}\n"
            f"  b: {shorten(str(b))}"
        )

    if a != sorted(numbers):
        raise AssertionFailure(
            f"{command}\nStack a is not sorted after the {len(operations)} operations\n"
            f"  a: {shorten(str(a))}"
        )


def sort(c, numbers, flags=(), **options):
    """Runs push_swap, checks that it sorts, and returns the operations."""

    args = [*flags, *numbers]
    command = command_text("push_swap", [str(arg) for arg in args])
    result = run(c, args, name="push_swap", **options)
    operations = parse_operations(command, result.stdout)
    check_sorted(command, numbers, operations)

    if "--bench" not in flags and result.stderr:
        raise AssertionFailure(
            f"{command}\nUnexpected output on stderr: "
            f"{shorten(repr(result.stderr.decode(errors='replace')))}"
        )

    return operations


def expect_error(c, args, **options):
    result = run(c, args, **options)

    if result.stderr != b"Error\n" or result.stdout:
        command = command_text(options.get("name") or program_name(c), args)
        raise AssertionFailure(
            f"{command}\n"
            f"Expected: 'Error\\n' on stderr and nothing on stdout\n"
            f"  stderr: {shorten(repr(result.stderr.decode(errors='replace')))}\n"
            f"  stdout: {shorten(repr(result.stdout.decode(errors='replace')))}"
        )


# ------------------------------------------------------------
# Inputs
# ------------------------------------------------------------


def disorder(numbers):
    pairs = len(numbers) * (len(numbers) - 1) // 2
    mistakes = sum(
        numbers[i] > numbers[j]
        for i in range(len(numbers))
        for j in range(i + 1, len(numbers))
    )

    return mistakes / pairs if pairs else 0


def random_numbers(seed, size):
    return random.Random(seed).sample(range(-100000, 100000), size)


def numbers_with_disorder(seed, size, target):
    """Returns numbers whose disorder is close to target."""

    rng = random.Random(seed)
    result = []

    # Inserting k places before the end creates exactly k mistakes
    for value in range(size):
        share = min(1, max(0, rng.gauss(target, 0.1)))
        result.insert(len(result) - round(share * len(result)), value)

    return result


# Arguments that are always wrong, whatever the way they are parsed
WRONG_ARGUMENTS = [
    ("word", ["0", "one", "2", "3"]),
    ("letter after a number", ["1", "2a", "3"]),
    ("letter before a number", ["1", "a2", "3"]),
    ("decimal number", ["1", "2.5", "3"]),
    ("comma", ["1,2", "3"]),
    ("only a minus sign", ["1", "-", "3"]),
    ("only a plus sign", ["1", "+", "3"]),
    ("two signs", ["1", "--2", "3"]),
    ("plus and minus", ["1", "+-2", "3"]),
    ("sign after a number", ["1", "2-", "3"]),
    ("sign between numbers", ["1", "2-3", "4"]),
    ("empty argument", ["", "1"]),
    ("wrong first argument", ["x", "1", "2"]),
    ("wrong last argument", ["1", "2", "x"]),
    ("only a wrong argument", ["abc"]),
    ("INT_MAX + 1", ["1", "2147483648"]),
    ("INT_MIN - 1", ["1", "-2147483649"]),
    ("only INT_MAX + 1", ["2147483648"]),
    ("2^32 + 5 (becomes 5 in an int)", ["1", "4294967301"]),
    ("LONG_MAX + 1", ["1", "9223372036854775808"]),
    ("2^64 + 5 (becomes 5 in a long)", ["1", "18446744073709551621"]),
    ("100 digits", ["1", "9" * 100]),
    ("duplicates", ["3", "2", "3"]),
    ("duplicates side by side", ["1", "1"]),
    ("duplicates in sorted numbers", ["1", "2", "3", "3"]),
    ("negative duplicates", ["-5", "2", "-5"]),
    ("duplicate zeros", ["0", "1", "0"]),
    ("0 and -0", ["0", "1", "-0"]),
    ("1 and 01", ["1", "2", "01"]),
    ("1 and +1", ["1", "2", "+1"]),
    ("duplicate in 500 numbers", [*map(str, range(499)), "0"]),
]


# ------------------------------------------------------------
# Build with AddressSanitizer
# ------------------------------------------------------------

# Makes the malloc number MALLOC_FAIL_AT fail, and then creates the file
# MALLOC_FAIL_FILE to tell that this malloc was reached
MALLOC_SOURCE = """
#include <fcntl.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

void *__real_malloc(size_t size);

void *__wrap_malloc(size_t size)
{
    static long count = 0;
    const char *fail_at = getenv("MALLOC_FAIL_AT");
    void *ptr;

    if (fail_at && count++ == atol(fail_at))
    {
        close(open(getenv("MALLOC_FAIL_FILE"), O_WRONLY | O_CREAT, 0600));
        return NULL;
    }

    ptr = __real_malloc(size);

    if (ptr)
        memset(ptr, 0xAA, size);

    return ptr;
}
"""

# Replaces the compiler called by the Makefile
COMPILER_WRAPPER = """#!/bin/sh
for arg in "$@"; do
    case "$arg" in
        -c|-E|-S|-M|-MM) exec {compiler} "$@" -g -fsanitize=address ;;
    esac
done
exec {compiler} "$@" -g -fsanitize=address {malloc} -Wl,--wrap=malloc
"""

_build_lock = threading.Lock()
_builds = {}


def sanitized_build(c):
    """Builds a copy of the project with AddressSanitizer, only once.
    Returns the directory of the copy."""

    with _build_lock:
        if c.project.name not in _builds:
            try:
                _builds[c.project.name] = _build_sanitized(c)
            except RuntimeError as error:
                _builds[c.project.name] = error

        build = _builds[c.project.name]

    if isinstance(build, Exception):
        raise RuntimeError(str(build))

    return build


def _build_sanitized(c):
    tmp = Path(tempfile.mkdtemp(prefix="test-42-c-"))
    atexit.register(shutil.rmtree, tmp, ignore_errors=True)

    tools = tmp / "bin"
    tools.mkdir()
    source = tmp / "malloc.c"
    source.write_text(MALLOC_SOURCE)
    malloc = tmp / "malloc.o"
    subprocess.run(["cc", "-c", str(source), "-o", str(malloc)], check=True)

    for name in ("cc", "gcc", "clang"):
        if compiler := shutil.which(name):
            wrapper = tools / name
            wrapper.write_text(
                COMPILER_WRAPPER.format(compiler=compiler, malloc=malloc)
            )
            wrapper.chmod(0o755)

    copy = tmp / "project"
    shutil.copytree(
        c.project_dir, copy, ignore=shutil.ignore_patterns(".git"), symlinks=True
    )
    env = {**os.environ, "PATH": f"{tools}:{os.environ['PATH']}"}

    for target in ("fclean", c.project.build.target):
        result = subprocess.run(
            ["make", target],
            cwd=copy,
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            errors="replace",
        )

        if result.returncode != 0:
            raise RuntimeError(
                f"could not build with AddressSanitizer:\n{result.stdout[-3000:]}"
            )

    executable = copy / program_name(c)

    if not executable.is_file() or b"__asan_init" not in executable.read_bytes():
        raise RuntimeError(
            "could not build with AddressSanitizer: the Makefile must call the "
            "compiler as cc, gcc or clang"
        )

    return copy


SANITIZER_ENV = {
    "ASAN_OPTIONS": f"detect_leaks=1:exitcode={SANITIZER_EXIT_CODE}",
}


def run_sanitized(c, args, **options):
    return run(
        c,
        args,
        directory=sanitized_build(c),
        env={**SANITIZER_ENV, **options.pop("env", {})},
        **options,
    )


def run_malloc_failures(c, args, limit, **options):
    """Runs the program once per malloc, up to limit, each time making
    another one fail. Returns the number of failures tried."""

    with tempfile.TemporaryDirectory() as tmp:
        for index in range(limit):
            reached = Path(tmp) / f"reached_{index}"
            env = {"MALLOC_FAIL_AT": str(index), "MALLOC_FAIL_FILE": str(reached)}

            try:
                run_sanitized(c, args, env=env, **options)
            except AssertionFailure as error:
                raise AssertionFailure(f"When malloc #{index} fails: {error}") from None

            if not reached.exists():
                return index

    return limit
