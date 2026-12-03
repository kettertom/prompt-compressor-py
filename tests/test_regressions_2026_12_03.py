"""Regressions found by the weekly code-health run on 2026-12-03.

The JS library's stack-trace step cut code after `except SomeError:` /
`class X(Exception):` (fixed in npm 1.0.5). The Python port only matches
real frames and was never affected; these tests keep the two in sync.
"""
import ast
import re

from prompt_compressor import compress
from prompt_compressor.algorithms.code import truncate_stack_traces

LEVELS = ("none", "very-low", "low", "medium")
EXCEPT = "```python\ntry:\n    v = int(x)\nexcept ValueError:\n    v = 0\n    log(v)\n    a = 1\n    b = 2\n    c = 3\nprint(v)\n```"
CLASS = (
    "```python\nclass ConfigError(Exception):\n    def __init__(self, key, msg):\n"
    "        self.key = key\n        self.msg = msg\n        super().__init__(msg)\n\n"
    "    def __str__(self):\n        return f\"{self.key}: {self.msg}\"\n```"
)


def _block(out):
    return re.search(r"```python\n([\s\S]*?)```", out).group(1)


def test_code_after_except_or_exception_is_never_truncated():
    for level in LEVELS:
        for src, must in ((EXCEPT, "c = 3"), (CLASS, "def __str__")):
            out = compress(src, level=level).output
            assert "more frames" not in out, level
            assert must in out, level
            ast.parse(_block(out))
    assert truncate_stack_traces(EXCEPT) == EXCEPT
    assert truncate_stack_traces(CLASS) == CLASS


def test_real_python_traceback_is_still_truncated():
    tb = "Traceback (most recent call last):\n" + "".join(
        f'  File "m{i}.py", line {i}, in f{i}\n    call_{i}()\n' for i in range(8)
    ) + "ValueError: bad"
    out = truncate_stack_traces(tb)
    assert "more frames" in out
    assert "m0.py" in out and "m7.py" not in out
    assert out.endswith("ValueError: bad")
