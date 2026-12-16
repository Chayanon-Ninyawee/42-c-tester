import re

from framework.result import AssertionFailure
from framework.suites import read_readme, readme_suite

# The project must be done by exactly 2 learners
suite = readme_suite(logins=2)


@suite.case("contributions of both learners")
def test_contributions(c):
    if not re.search(r"contribut", read_readme(c), re.IGNORECASE):
        raise AssertionFailure("The README.md does not mention the contributions")


@suite.case("mentions the disorder and its thresholds")
def test_thresholds(c):
    text = read_readme(c)

    if not re.search(r"disorder", text, re.IGNORECASE) or not re.search(
        r"0[.,]2|20\s*%", text
    ):
        raise AssertionFailure(
            "The README.md must explain the thresholds of the adaptive strategy"
        )
