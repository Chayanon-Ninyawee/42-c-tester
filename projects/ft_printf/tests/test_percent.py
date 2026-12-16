from framework import TestSuite
from printf_helpers import register_calls

suite = TestSuite("%%")

register_calls(
    suite,
    [
        ("alone", ("%%",)),
        ("text around", ("100%% sure",)),
        ("several in a row", ("%%%%%%",)),
        ("before conversion letters", ("%%d %%s %%c %%p %%x",)),
        ("followed by a conversion", ("%%%d%%%s%%", "42", '"abc"')),
        ("does not consume an argument", ("%% %d %% %d", "1", "2")),
    ],
)
