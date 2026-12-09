"""Shared OCR line filters and IR text extraction (used by the BM25 index, lambda_3 coverage and attr_fill).

Confidence tiers (configs/ocr.yaml ocr_post.conf_tiers):
  index     >= 0.6  lines that go into the BM25 index and count for OCR coverage
  evidence  >= 0.8  lines attr_fill may cite as evidence for a value
  noisy_page        a page where >= noisy_share of its lines are below noisy_line (0.5); retrieval down-weights it
"""
from __future__ import annotations

import re

JUNK = re.compile(r"^(?=[^\W_]*\d)(?=[^\W_]*[^\W\d_])[^\W_]{1,3}$")  # <= 3 chars mixing digits and letters: "C9", "1E", "N4"
_NON_TEXT_KEYS = {"id", "source", "target", "parent", "child", "group", "sets", "schema_version", "type", "style"}


def is_junk(token: str) -> bool:
    """an OCR fragment of <= 3 characters that mixes digits and letters (noise, not a label or a number)"""
    return bool(JUNK.match(token.strip()))


def clean_line(text: str) -> str:
    """drop junk fragments from a line; '' when nothing is left"""
    return " ".join(t for t in text.split() if not is_junk(t.strip(".,;:()[]")))


def ir_texts(ir: dict) -> list[str]:
    """every printed string and number in a TypeIR's content (labels, times, cell texts, values); ids and style left out"""
    out = []

    def walk(v, key=""):
        if key in _NON_TEXT_KEYS:
            return
        if isinstance(v, dict):
            for k, x in v.items():
                walk(x, k)
        elif isinstance(v, list):
            for x in v:
                walk(x, key)
        elif isinstance(v, bool) or v is None:
            return
        elif isinstance(v, (int, float)):
            out.append(str(int(v)) if float(v).is_integer() else str(v))
        elif isinstance(v, str) and v.strip():
            out.append(v.strip())

    walk({k: v for k, v in ir.items() if k not in _NON_TEXT_KEYS})
    return out
