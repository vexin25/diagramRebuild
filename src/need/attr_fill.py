"""attr_fill evidence check (S12.2 builds retrieval and extraction on top of this).

The plan's rule: a filled value must appear in the OCR text; the output is (value, page, source snippet), and no
evidence means abstain. find_evidence() is that check: it looks for `value` in OCR lines with
conf >= conf_tiers.evidence (0.8), comparing with match_text against the whole line and against every run of
consecutive tokens of the line as long as the value (+-1 token). Numbers and dates must match exactly.
"""
from __future__ import annotations

from src.common.textmatch import match_text


def _windows(tokens: list[str], n: int):
    for k in {max(1, n - 1), n, n + 1}:
        for i in range(0, max(0, len(tokens) - k) + 1):
            yield " ".join(tokens[i:i + k])


def find_evidence(value: str, pages: dict[str, dict], mode: str = "auto", min_conf: float = 0.8) -> list[dict]:
    """pages: page_id -> OCR page JSON (with text_norm). Returns [{value, page_id, snippet, conf}] best first."""
    want = str(value).strip()
    if not want:
        return []
    n = len(want.split())
    hits = []
    for pid, p in pages.items():
        for l in p["lines"]:
            if l["conf"] < min_conf:
                continue
            text = l.get("text_norm", l["text"])
            if match_text(want, text, mode) or any(match_text(want, w, mode) for w in _windows(text.split(), n)):
                hits.append(dict(value=want, page_id=pid, snippet=l["text"], conf=l["conf"]))
    return sorted(hits, key=lambda h: -h["conf"])
