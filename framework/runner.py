import importlib.util
import resource
import sys
from concurrent.futures import Executor, Future, ThreadPoolExecutor
from pathlib import Path

from .builder import BuildError, create_builder
from .c import CContext
from .color import Color, color
from .gfm_norminette import GFMNorminetteError, run_gfm_norminette
from .norminette import NorminetteError, run_norminette
from .result import (
    AssertionFailure,
    TestResult,
    TestResults,
    TestStatus,
    UnexpectedResult,
)

# Test programs inherit this stack limit, so a large stack array crashes the
# same way it would with the usual 8 MiB default on Linux and macOS
TEST_STACK_LIMIT = 8 * 1024 * 1024


def limit_stack():
    soft, hard = resource.getrlimit(resource.RLIMIT_STACK)

    if soft == resource.RLIM_INFINITY or soft > TEST_STACK_LIMIT:
        resource.setrlimit(resource.RLIMIT_STACK, (TEST_STACK_LIMIT, hard))


class TestSuite:
    def __init__(self, name: str):
        self.name = name
        self.tests = []

    def case(self, name: str):
        def decorator(function):
            self.tests.append((name, function))
            return function

        return decorator

    def submit(
        self,
        context: CContext,
        executor: Executor,
    ) -> list[Future]:
        return [
            executor.submit(self._run_case, context, name, function)
            for name, function in self.tests
        ]

    def run(
        self,
        context: CContext,
        results: TestResults,
        futures: list[Future] | None = None,
    ):
        """Prints the results in order. Without futures, runs each case here."""

        print()
        print(color(self.name, Color.BOLD, Color.CYAN))

        for index, (name, function) in enumerate(self.tests):
            if futures is None:
                if context.debug:
                    print("\n")
                    print(color(f"[DEBUG] {name}", Color.CYAN))

                result = self._run_case(context, name, function)
            else:
                result = futures[index].result()

            self._print_result(context, result)
            results.add(result)

    @staticmethod
    def _run_case(context, name, function) -> TestResult:
        try:
            note = function(context)

        except AssertionFailure as error:
            return TestResult(
                name=name,
                status=TestStatus.FAIL,
                message=str(error),
            )

        except UnexpectedResult as error:
            return TestResult(
                name=name,
                status=TestStatus.UNEXPECTED,
                message=str(error),
            )

        except Exception as error:
            return TestResult(
                name=name,
                status=TestStatus.ERROR,
                message=str(error),
            )

        return TestResult(
            name=name,
            status=TestStatus.PASS,
            # A case can return a string to show next to its name
            message=note if isinstance(note, str) else "",
        )

    @staticmethod
    def _print_result(context, result: TestResult):
        name = result.name

        if result.status == TestStatus.PASS:
            note = color(f" ({result.message})", Color.CYAN) if result.message else ""

            if context.debug:
                print(f"  {color('[PASS]', Color.GREEN)}{note}")
            else:
                print(f"  {color('[PASS]', Color.GREEN)} " f"{name}{note}")

        elif result.status == TestStatus.FAIL:
            if context.debug:
                print(f"  {color('[FAIL]', Color.RED)}")
            else:
                print(f"  {color('[FAIL]', Color.RED)} " f"{name}")

            for line in result.message.splitlines():
                print(f"         {color(line, Color.RED)}")

        elif result.status == TestStatus.UNEXPECTED:
            print(f"  {color('[UNEXPECTED]', Color.YELLOW)} " f"{name}")

            for line in result.message.splitlines():
                print(f"         {color(line, Color.YELLOW)}")

        elif context.debug:
            print(f"  {color('[ERROR]', Color.MAGENTA)} " f"{result.message}")
        else:
            print(f"  {color('[ERROR]', Color.MAGENTA)} " f"{name}: {result.message}")


def get_framework_dir():
    return Path(__file__).resolve().parent.parent


def get_project_definition(
    project_name: str,
):
    return get_framework_dir() / "projects" / project_name / "project.py"


def load_project(project_name: str):
    project_file = get_project_definition(project_name)

    if not project_file.exists():
        raise FileNotFoundError(
            f"Unknown project: {project_name}\n"
            f"Missing project definition:\n"
            f"  {project_file}"
        )

    spec = importlib.util.spec_from_file_location(
        f"project_{project_name}",
        project_file,
    )

    if spec is None or spec.loader is None:
        raise ImportError(f"Cannot load project definition: " f"{project_file}")

    module = importlib.util.module_from_spec(spec)

    spec.loader.exec_module(module)

    if not hasattr(module, "project"):
        raise ValueError(f"{project_file} must define " "a 'project' variable")

    return module.project


def load_test(test_file: Path):
    spec = importlib.util.spec_from_file_location(
        test_file.stem,
        test_file,
    )

    if spec is None or spec.loader is None:
        raise ImportError(f"Cannot load {test_file}")

    module = importlib.util.module_from_spec(spec)

    # Lets tests import helper modules that live next to them
    test_dir = str(test_file.parent)

    if test_dir not in sys.path:
        sys.path.insert(0, test_dir)

    spec.loader.exec_module(module)

    return module


def find_test_files(
    project,
):
    test_dir = (
        get_framework_dir() / "projects" / (project.test_dir or project.name) / "tests"
    )

    if not test_dir.exists():
        return []

    test_files = []

    for test_name in project.tests:
        test_file = test_dir / f"test_{test_name}.py"

        if not test_file.exists():
            raise FileNotFoundError(
                f"Test '{test_name}' is listed in the project "
                f"definition but does not exist:\n"
                f"  {test_file}"
            )

        test_files.append(test_file)

    return test_files


def run_project(
    project_name: str,
    project_dir: Path,
    selected_tests: list[str],
    debug: bool = False,
    jobs: int = 1,
):
    project = load_project(project_name)

    project.directory = project_dir

    print(
        color(
            "42 C Tester",
            Color.BOLD,
            Color.CYAN,
        )
    )
    print(
        color(
            "────────────────────────────────────",
            Color.CYAN,
        )
    )

    print(f"{color('Project:', Color.BOLD)}   {project.name}")
    print(f"{color('Directory:', Color.BOLD)} {project_dir}")

    norminette_failed = False
    gfm_norminette_failed = False

    # --------------------------------------------------------
    # Official Norminette
    # --------------------------------------------------------

    if project.norminette.enabled:
        print()
        print(
            color(
                "Running Norminette...",
                Color.BOLD,
                Color.YELLOW,
            )
        )

        try:
            run_norminette(
                project_dir,
                project.norminette.paths,
            )

        except NorminetteError as error:
            norminette_failed = True

            print()
            print(
                color(
                    f"[NORMINETTE ERROR] {error}",
                    Color.BOLD,
                    Color.RED,
                )
            )

        else:
            print()
            print(
                color(
                    "[NORMINETTE PASS]",
                    Color.GREEN,
                )
            )

    # --------------------------------------------------------
    # GFM-Norminette
    # --------------------------------------------------------

    if project.gfm_norminette.enabled:
        print()

        try:
            if not run_gfm_norminette(project_dir):
                gfm_norminette_failed = True

        except GFMNorminetteError as error:
            gfm_norminette_failed = True

            print()
            print(
                color(
                    f"[GFM-NORMINETTE ERROR] {error}",
                    Color.BOLD,
                    Color.RED,
                )
            )

    # --------------------------------------------------------
    # Build
    # --------------------------------------------------------

    print()
    print(
        color(
            "Building...",
            Color.BOLD,
            Color.YELLOW,
        )
    )

    try:
        builder = create_builder(
            project_dir,
            project.build,
        )

        builder.build()

    except BuildError as error:
        print()
        print(
            color(
                f"[BUILD ERROR] {error}",
                Color.BOLD,
                Color.RED,
            )
        )
        return

    # --------------------------------------------------------
    # Tests
    # --------------------------------------------------------

    test_files = find_test_files(project)

    if selected_tests:
        selected = set(selected_tests)

        test_files = [
            path for path in test_files if path.stem.removeprefix("test_") in selected
        ]

    if not test_files:
        print()
        print(
            color(
                "No tests found.",
                Color.YELLOW,
            )
        )
        return

    limit_stack()

    context = CContext(
        project,
        debug=debug,
        asan=True,
    )

    results = TestResults()

    suites = []

    for test_file in test_files:
        module = load_test(test_file)

        if not hasattr(module, "suite"):
            print(
                color(
                    f"[WARNING] {test_file.name} has no suite",
                    Color.YELLOW,
                )
            )
            continue

        suites.append(module.suite)

    # Debug output is printed while a test runs, so it stays sequential
    if debug or jobs <= 1:
        for suite in suites:
            suite.run(
                context,
                results,
            )
    else:
        executor = ThreadPoolExecutor(max_workers=jobs)

        try:
            # Every case is queued up front; results print in order
            futures = [suite.submit(context, executor) for suite in suites]

            for suite, suite_futures in zip(suites, futures):
                suite.run(
                    context,
                    results,
                    suite_futures,
                )
        finally:
            executor.shutdown(cancel_futures=True)

    # --------------------------------------------------------
    # Summary
    # --------------------------------------------------------

    print()
    print(
        color(
            "────────────────────────────────────",
            Color.CYAN,
        )
    )

    if project.norminette.enabled:
        if norminette_failed:
            print(f"{color('Norminette:', Color.RED)} FAIL")
        else:
            print(f"{color('Norminette:', Color.GREEN)} PASS")

    if project.gfm_norminette.enabled:
        if gfm_norminette_failed:
            print(f"{color('GFM-Norminette:', Color.RED)} FAIL")
        else:
            print(f"{color('GFM-Norminette:', Color.GREEN)} PASS")

    print(f"{color('Passed:', Color.GREEN)} {results.passed}")
    print(f"{color('Failed:', Color.RED)} {results.failed}")
    print(f"{color('Unexpected:', Color.YELLOW)} " f"{results.unexpected}")
    print(f"{color('Errors:', Color.MAGENTA)} {results.errors}")
    print(f"{color('Total:', Color.BOLD)}  {results.total}")

    print(
        color(
            "────────────────────────────────────",
            Color.CYAN,
        )
    )
