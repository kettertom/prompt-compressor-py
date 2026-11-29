"""Regressions found by the weekly code-health run on 2026-11-29."""
import ast
import re

from prompt_compressor import compress
from prompt_compressor.algorithms.language import remove_fillers, remove_parentheticals
from prompt_compressor.algorithms.structural import normalize_indentation, normalize_whitespace

LEVELS = ("none", "very-low", "low", "medium")
PY = "```python\ndef f(x):\n    if x:\n        return 1\n    return 0\n```"
TWO = "```js\nif (a) {\n  if (b) {\n    go();\n  }\n}\n```"


def _block(out, lang):
    return re.search(r"```" + lang + r"\n([\s\S]*?)```", out).group(1)


def test_python_code_still_compiles_at_every_level():
    for level in LEVELS:
        ast.parse(_block(compress(PY, level=level).output, "python"))


def test_two_space_code_keeps_nesting_and_calls():
    for level in LEVELS:
        body = _block(compress(TWO, level=level).output, "js")
        assert "  if (b) {\n    go();\n  }" in body, level


def test_normalize_whitespace_keeps_indentation():
    assert normalize_whitespace(PY) == PY
    assert normalize_whitespace("a   b\n    indented  line") == "a b\n    indented line"


def test_normalize_indentation_only_halves_steps_of_four():
    assert normalize_indentation(TWO) == TWO
    assert normalize_indentation("```py\nif x:\n    y\n        z\n```") == "```py\nif x:\n  y\n    z\n```"


def test_rules_and_ids_after_colon_are_kept():
    t = "Here is what you must never do: share passwords.\nHere is the account to use: ACC-7781."
    for level in LEVELS:
        out = compress(t, level=level).output
        assert "share passwords" in out and "ACC-7781" in out, level


def test_sentence_initial_filler_keeps_capital():
    assert remove_fillers("Basically, you should check twice.") == "You should check twice."
    assert compress("In order to escalate, open a ticket.", level="low").output == "To escalate, open a ticket."


def test_parentheticals_keep_function_calls():
    assert remove_parentheticals("Call f() then g(). A test ( ) here.") == "Call f() then g(). A test here."
    assert remove_parentheticals("```js\ngo();\n```") == "```js\ngo();\n```"
