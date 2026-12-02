"""Exhaustive numeral audit for paper/PAPER.md (no allowlist).

Every token in the manuscript body that contains a digit, and every cardinal number word, must lie inside
the passage of at least one claim in claims.yaml (any kind). Citation keys, URLs and Pandoc image
attribute blocks are syntax, not prose, and are removed before scanning; nothing else is exempt. The YAML front matter is
scanned too (the title has no numerals). Computation claims are checked separately by `papers claims`,
which matches each bound numeral to the recorded result; this script checks that no numeral escapes binding.

Usage: python3 scripts/audit_numbers.py   (from the repository root; exit 1 if any numeral is unbound)
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
WORDS = ("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen "
         "seventeen eighteen nineteen twenty thirty forty fifty sixty seventy eighty ninety hundred hundreds "
         "thousand thousands million millions half twice dozen").split()
WORD_RE = re.compile(r"\b(" + "|".join(WORDS) + r")\b", re.I)
DIGIT_RE = re.compile(r"[^\s()\[\],;:]*\d[^\s()\[\],;:]*")


def norm(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip()


def strip_syntax(text: str) -> str:
    text = re.sub(r"@[A-Za-z][\w:-]*\d[\w:-]*", "@KEY", text)  # Pandoc citation keys
    text = re.sub(r"https?://\S+", "URL", text)
    text = re.sub(r"\)\{[^}]*\}", ")", text)  # Pandoc attribute block after an image, e.g. {width=...}
    return text


def main() -> int:
    paper = (ROOT / "paper" / "PAPER.md").read_text()
    body = paper.split("## References")[0]
    claims = yaml.safe_load((ROOT / "claims.yaml").read_text())["claims"]
    passages = [strip_syntax(norm(c["passage"])) for c in claims]
    unbound, total = [], 0
    for lineno, line in enumerate(body.splitlines(), 1):
        clean = norm(strip_syntax(line))
        spans = []  # character spans of the line covered by some claim passage
        for p in passages:
            i = clean.find(p)
            while p and i >= 0:
                spans.append((i, i + len(p)))
                i = clean.find(p, i + 1)
        tokens = [(m.start(), m.end(), m.group(0)) for m in DIGIT_RE.finditer(clean)]
        tokens += [(m.start(), m.end(), m.group(0)) for m in WORD_RE.finditer(clean)]
        for a, b, tok in tokens:
            total += 1
            if not any(lo <= a and b <= hi for lo, hi in spans):
                unbound.append((lineno, tok, clean[max(0, a - 50):b + 30]))
    for lineno, tok, ctx in unbound:
        print(f"UNBOUND line {lineno}: {tok!r} in ...{ctx}...")
    print(f"{total} numeral tokens scanned, {len(unbound)} unbound")
    return 1 if unbound else 0


if __name__ == "__main__":
    sys.exit(main())
