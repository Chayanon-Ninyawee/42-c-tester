import subprocess

from framework import TestSuite
from framework.result import AssertionFailure
from push_swap_helpers import program_name

suite = TestSuite("functions and global variables")

ALLOWED = {"read", "write", "malloc", "free", "exit"}

# Added by the compiler, not called by the project
COMPILER = {
    "memcpy",
    "memmove",
    "memset",
    "memcmp",
    "__stack_chk_fail",
    "__libc_start_main",
    "__gmon_start__",
    "__cxa_finalize",
    "_ITM_deregisterTMCloneTable",
    "_ITM_registerTMCloneTable",
}

COMPILER_VARIABLES = {"__data_start", "data_start", "__dso_handle", "__TMC_END__"}


def nm(c, *options):
    result = subprocess.run(
        ["nm", *options, program_name(c)],
        cwd=c.project_dir,
        capture_output=True,
        text=True,
    )

    if result.returncode != 0:
        raise RuntimeError(f"nm failed:\n{result.stderr}")

    return result.stdout


@suite.case("only authorized external functions")
def test_external_functions(c):
    symbols = {
        line.split()[-1].split("@")[0] for line in nm(c, "-D", "-u").splitlines()
    }
    forbidden = symbols - ALLOWED - COMPILER

    if forbidden:
        raise AssertionFailure(
            "Uses functions that are not authorized: " + ", ".join(sorted(forbidden))
        )


@suite.case("no global variable")
def test_global_variables(c):
    found = set()

    for line in nm(c, "--format=sysv").splitlines():
        columns = [column.strip() for column in line.split("|")]

        if len(columns) < 7 or columns[3] != "OBJECT":
            continue

        name, section = columns[0], columns[6]

        # A static variable inside a function is called name.number
        if section in (".data", ".bss") and "." not in name and "@" not in name:
            found.add(name)

    found -= COMPILER_VARIABLES

    if found:
        raise AssertionFailure("Global variables: " + ", ".join(sorted(found)))
