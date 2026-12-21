"""Regressions found by the weekly code-health run on 2026-12-20.

The same cases live in the JS port (test/regressions-2026-12-21.test.js in
kettertom/prompt-compressor) so the two ports stay in step.

- ``` blocks with no language had both // and # stripped: `n // 2` became `n`,
  `#include <stdio.h>` and Markdown headings were deleted
- inline `#` was cut in shell (`${#arr[@]}`), unlike the JS port
- lead-in removal ("Please note:", "Note:", "Kindly") differed from the JS port
"""
import pytest

from prompt_compressor import compress
from prompt_compressor.algorithms.code import strip_code_comments
from prompt_compressor.algorithms.language import remove_fillers


def test_prose_lines_starting_with_hash_are_kept():
    text = ("Steps:\n#1 check the logs\n#2 restart the job\n"
            "#urgent tickets go first.\nPost in #general when done.")
    for level in ("low", "medium"):
        out = compress(text, level).output
        assert "#1 check the logs" in out, level
        assert "#2 restart the job" in out, level
        assert "#urgent tickets go first." in out, level
        assert "#general" in out, level
    assert strip_code_comments("#1 check the logs\n#2 restart") == "#1 check the logs\n#2 restart"
    assert strip_code_comments("# Rules\nBe brief.") == "# Rules\nBe brief."


BARE_KEEP = [
    "```\nhalf = n // 2\n```",
    "```\n#include <stdio.h>\nint main(void) { return 0; }\n```",
    "```\n# Title\nSome text\n```",
    "```\necho ${#arr[@]}\nls /tmp/*.log  # list\n```",
    "```\nx = 1  # keep this note\n```",
]


@pytest.mark.parametrize("code", BARE_KEEP)
def test_bare_fence_code_is_kept(code):
    assert strip_code_comments(code) == code
    for level in ("low", "medium"):
        out = compress("Run this:\n" + code + "\nDone.", level).output
        for line in code.split("\n")[1:-1]:
            assert " ".join(line.split()) in " ".join(out.split()), (level, line)


def test_bare_fence_whole_line_slash_comment_removed():
    assert strip_code_comments("```\n// setup\nconst a = 1;\n```") == "```\n\nconst a = 1;\n```"


def test_fences_with_a_language_still_lose_comments():
    assert strip_code_comments("```python\n# setup\nx = 1\n```") == "```python\n\nx = 1\n```"
    assert strip_code_comments("```js\nconst a = 1; // note\n```") == "```js\nconst a = 1;\n```"
    # inline # is too ambiguous to cut, same as the JS port
    assert strip_code_comments("```bash\necho ${#arr[@]}\n```") == "```bash\necho ${#arr[@]}\n```"
    assert strip_code_comments("```python title=x\n# c\nx = 1\n```") == "```python title=x\n\nx = 1\n```"


# Shared with the JS port: input -> output of the filler / lead-in step
LEAD_INS = [
    ("Please note that the key rotates daily.", "The key rotates daily."),
    ("Please note: the key rotates daily.", "The key rotates daily."),
    ("Note: use UTC.", "Use UTC."),
    ("It is important to note that tests must pass.", "Tests must pass."),
    ("It's important to note that tests must pass.", "Tests must pass."),
    ("It should be noted that tests must pass.", "Tests must pass."),
    ("It is worth noting that 2 > 1.", "2 > 1."),
    ("Please be advised that we log calls.", "We log calls."),
    ("It goes without saying that tests must pass.", "Tests must pass."),
    ("What this means is that the cache is cold.", "The cache is cold."),
    ("In other words, be brief.", "Be brief."),
    ("As mentioned above, use UTC.", "Use UTC."),
    ("For the record, we never store PII.", "We never store PII."),
    ("Kindly reply in English.", "Reply in English."),
    ("Reply soon; please note that the key rotates.", "Reply soon; the key rotates."),
    ("Be brief. Please note that you must never share PII.", "Be brief. You must never share PII."),
]


@pytest.mark.parametrize("text,expected", LEAD_INS)
def test_lead_ins_match_js_port(text, expected):
    assert remove_fillers(text) == expected
