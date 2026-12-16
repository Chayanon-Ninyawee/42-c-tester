"""Test suites that are the same for every project."""

import re
import shutil
import subprocess
import tempfile
from contextlib import contextmanager
from pathlib import Path

from .result import AssertionFailure
from .runner import TestSuite


@contextmanager
def project_copy(c, output):
    """The other tests use the built file while these tests delete it,
    so they work on a copy."""

    with tempfile.TemporaryDirectory(prefix="test-42-c-") as tmp:
        copy = Path(tmp) / "project"
        shutil.copytree(
            c.project_dir,
            copy,
            ignore=shutil.ignore_patterns(".git"),
            symlinks=True,
        )
        make(copy, "fclean")
        # A file left by an older Makefile must not count as built
        (copy / output).unlink(missing_ok=True)
        yield copy


def make(directory, target):
    result = subprocess.run(
        ["make", target],
        cwd=directory,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        errors="replace",
        timeout=120,
    )

    if result.returncode != 0:
        raise AssertionFailure(f"make {target} failed:\n{result.stdout}")

    return result.stdout


def require_output(directory, output, target):
    if not (directory / output).is_file():
        raise AssertionFailure(
            f"make {target} did not create {output} at the root of the project"
        )


def object_files(directory):
    return sorted(str(p.relative_to(directory)) for p in directory.rglob("*.o"))


def makefile_suite(output, check_re=True):
    """Checks the Makefile of a project that builds the file `output`.

    check_re must be False when `make re` does not build this file, which is
    the case for a bonus program."""

    suite = TestSuite("Makefile")

    @suite.case(f"builds {output} at the root of the project")
    def test_build(c):
        with project_copy(c, output) as directory:
            make(directory, c.project.build.target)
            require_output(directory, output, c.project.build.target)

    @suite.case(f"clean removes the objects and keeps {output}")
    def test_clean(c):
        with project_copy(c, output) as directory:
            make(directory, c.project.build.target)
            make(directory, "clean")
            require_output(directory, output, f"{c.project.build.target} then clean")

            if left := object_files(directory):
                raise AssertionFailure(f"make clean left: {', '.join(left)}")

    @suite.case(f"fclean removes the objects and {output}")
    def test_fclean(c):
        with project_copy(c, output) as directory:
            make(directory, c.project.build.target)
            make(directory, "fclean")
            left = object_files(directory)

            if (directory / output).exists():
                left.append(output)

            if left:
                raise AssertionFailure(f"make fclean left: {', '.join(left)}")

    def test_re(c):
        with project_copy(c, output) as directory:
            make(directory, c.project.build.target)
            # A file that is not rebuilt keeps this content
            (directory / output).write_bytes(b"old")
            make(directory, "re")
            require_output(directory, output, "re")

            if (directory / output).read_bytes() == b"old":
                raise AssertionFailure(f"make re did not rebuild {output}")

    if check_re:
        suite.case(f"re rebuilds {output}")(test_re)

    @suite.case("does not relink")
    def test_relink(c):
        with project_copy(c, output) as directory:
            target = c.project.build.target
            make(directory, target)
            before = (directory / output).stat().st_mtime_ns
            log = make(directory, target)

            if (directory / output).stat().st_mtime_ns != before:
                raise AssertionFailure(
                    f"a second make {target} rebuilt {output}:\n{log}"
                )

    return suite


README_FIRST_LINE = re.compile(
    r"([*_])This project has been created as part of the 42 curriculum by "
    r"(\S.*?)\.?\1\.?"
)


def read_readme(c):
    path = c.project_dir / "README.md"

    if not path.is_file():
        raise AssertionFailure("There is no README.md at the root of the project")

    return path.read_text(errors="replace")


def readme_suite(sections=("Description", "Instructions", "Resources"), logins=None):
    """Checks the README.md. logins is the exact number of logins expected on
    the first line, if the subject gives one."""

    suite = TestSuite("README.md")

    @suite.case("first line")
    def test_first_line(c):
        first = (read_readme(c).splitlines() or [""])[0].strip()
        match = README_FIRST_LINE.fullmatch(first)

        if not match:
            raise AssertionFailure(
                "Wrong first line\n"
                "Expected: '*This project has been created as part of the 42 "
                "curriculum by <login>.*'\n"
                f"Actual:   {first!r}"
            )

        # Placeholders such as <login2> do not count
        found = re.findall(r"(?<![\w<-])[a-z][\w-]*(?![\w>-])", match[2])

        if logins is not None and len(found) != logins:
            raise AssertionFailure(
                f"The first line must name {logins} logins\n" f"Actual:   {first!r}"
            )

    def register_section(title):
        @suite.case(f"{title} section")
        def test(c):
            if not re.search(
                rf"^#+.*\b{title}\b", read_readme(c), re.MULTILINE | re.IGNORECASE
            ):
                raise AssertionFailure(f"There is no {title!r} section")

    for title in sections:
        register_section(title)

    return suite
