"""Structural algorithms — risk level: none / very-low"""

import re
import unicodedata

from ._units import outside_fences


# ─── NONE ────────────────────────────────────────────────────────────────────

def normalize_whitespace(text: str) -> str:
    """Collapse runs of spaces/tabs inside a line, strip trailing whitespace,
    collapse 3+ blank lines. Leading indentation is kept, and ``` code blocks
    are left untouched apart from trailing spaces (Python/YAML need indentation)."""
    out = []
    for part in re.split(r"(```[\s\S]*?```)", text):
        if part.startswith("```"):
            out.append("\n".join(l.rstrip() for l in part.split("\n")))
            continue
        lines = [re.sub(r"(\S)[ \t]+", r"\1 ", line).rstrip() for line in part.split("\n")]
        result, blank_count = [], 0
        for line in lines:
            if line.strip() == "":
                blank_count += 1
                if blank_count <= 2:
                    result.append(line)
            else:
                blank_count = 0
                result.append(line)
        out.append("\n".join(result))
    return "".join(out)


def normalize_unicode(text: str) -> str:
    """Replace fancy unicode punctuation with ASCII equivalents."""
    replacements = {
        "\u2018": "'", "\u2019": "'",   # curly single quotes
        "\u201c": '"', "\u201d": '"',   # curly double quotes
        "\u2013": "-", "\u2014": "-",   # en/em dash
        "\u2026": "...",               # ellipsis
        "\u00a0": " ",                 # non-breaking space
        "\u200b": "",                  # zero-width space
        "\ufeff": "",                  # BOM
    }
    for orig, repl in replacements.items():
        text = text.replace(orig, repl)
    return unicodedata.normalize("NFC", text)


def strip_ansi(text: str) -> str:
    """Remove ANSI escape codes."""
    return re.sub(r"\x1b\[[0-9;]*[mGKHF]", "", text)


def normalize_punctuation(text: str) -> str:
    """Remove redundant punctuation (e.g. '!!!!' -> '!')."""
    # Only in prose, and only right after a word ("What??" -> "What?"): inside
    # ``` code, `a ?? b` and `!!x` are operators, not typos.
    def _block(t: str) -> str:
        t = re.sub(r"(?<=\S)([!?]){2,}(?!=)", r"\1", t)
        return re.sub(r"\.{4,}", "...", t)
    return outside_fences(text, _block)


# ─── VERY-LOW ────────────────────────────────────────────────────────────────

def strip_license_headers(text: str) -> str:
    """Remove common license header blocks at the top of files."""
    patterns = [
        r"^/\*[\s\S]*?(?:license|copyright|MIT|Apache|GPL)[\s\S]*?\*/\s*",
        r"^(?:#[^\n]*(?:license|copyright|MIT|Apache|GPL)[^\n]*\n)+",
    ]
    for p in patterns:
        text = re.sub(p, "", text, flags=re.IGNORECASE | re.MULTILINE)
    return text


def normalize_indentation(text: str) -> str:
    """Convert 4-space indents to 2-space inside ``` code blocks, only when the
    whole block is indented in steps of 4 (halving 2-space code would merge
    nesting levels)."""
    def _block(m: "re.Match") -> str:
        block = m.group(0)
        indents = [len(l) - len(l.lstrip(" ")) for l in block.split("\n") if l.startswith(" ")]
        if not indents or any(n % 4 for n in indents):
            return block
        return "\n".join(" " * ((len(l) - len(l.lstrip(" "))) // 2) + l.lstrip(" ") if l.startswith(" ") else l
                         for l in block.split("\n"))
    return re.sub(r"```[\s\S]*?```", _block, text)
