from framework import TestSuite
from printf_helpers import register_calls

suite = TestSuite("text without conversions")

register_calls(
    suite,
    [
        ("empty format", ("",)),
        ("one character", ("a",)),
        ("sentence", ("Hello, world!",)),
        ("newlines and tabs", ("\n\tline one\n\n\tline two\n",)),
        ("backslashes and quotes", ("\\n \"quoted\" 'single'",)),
        ("conversion letters without %", ("cspdiuxX 0x42 -0. # +",)),
        ("non-ascii bytes", ("héllo 日本語 \x7f",)),
        ("long text", ("0123456789" * 1000,)),
        ("several calls in a row", ("first",), ("",), ("second\n",), ("third",)),
    ],
)
