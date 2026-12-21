"""Regressions found by the weekly code-health run on 2026-12-13.

- normalize_punctuation turned `a ?? b` into `a ? b` inside code, at every level
- strip_code_comments cut `//` and `#` inside strings ("https://x.com" ->
  "https:", "http://e.com/#x" -> "http://e.com/"), so code stopped compiling
"""
import ast
import re

from prompt_compressor import compress
from prompt_compressor.algorithms.code import strip_code_comments
from prompt_compressor.algorithms.structural import normalize_punctuation

LEVELS = ("none", "very-low", "low", "medium")


def test_double_question_mark_in_code_kept_at_every_level():
    code = "```js\nconst n = a ?? 0;\nlet b = !!x;\nc ??= 1;\n```"
    for level in LEVELS:
        out = compress(code, level).output
        assert "a ?? 0;" in out, level
        assert "!!x" in out, level
        assert "c ??= 1" in out, level


def test_punctuation_still_collapsed_in_prose():
    assert normalize_punctuation("What?? Really!!! Wait....") == "What? Really! Wait..."
    assert normalize_punctuation("use `a ?? b` here") == "use `a ?? b` here"


def test_hash_inside_python_strings_is_not_a_comment():
    code = (
        '```python\n# comment line\nurl = "http://e.com/#x"  # real comment\n'
        "s = \"it's # not a comment\"\nhalf = n // 2\n```"
    )
    for level in ("low", "medium"):
        out = compress(code, level).output
        body = re.search(r"```python\n([\s\S]*?)```", out).group(1)
        ast.parse(body)
        assert '"http://e.com/#x"' in body
        assert "\"it's # not a comment\"" in body
        # whole-line comments go; inline "# ..." stays, same as the JS port
        # (mid-line # is ambiguous: shell ${#arr[@]}, $#)
        assert "comment line" not in body


def test_double_slash_inside_js_strings_is_not_a_comment():
    code = '```js\nconst u = "https://x.com/a//b"; // real\nconst p = \'//cdn\';\nf(x); // call\n```'
    out = strip_code_comments(code)
    assert '"https://x.com/a//b";' in out
    assert "'//cdn'" in out
    assert "f(x);" in out
    assert "real" not in out and "// call" not in out
    for level in ("low", "medium"):
        assert '"https://x.com/a//b"' in compress(code, level).output
