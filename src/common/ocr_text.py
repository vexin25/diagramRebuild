"""Shared OCR line filters and IR text extraction (used by the BM25 index, lambda_3 coverage and attr_fill).

Confidence tiers (configs/ocr.yaml ocr_post.conf_tiers):
  index     >= 0.6  lines that go into the BM25 index and count for OCR coverage
  evidence  >= 0.8  lines attr_fill may cite as evidence for a value
  noisy_page        a page where >= noisy_share of its lines are below noisy_line (0.5); retrieval down-weights it
"""
from __future__ import annotations

import re

JUNK = re.compile(r"^(?=[^\W_]*\d)(?=[^\W_]*[^\W\d_])[^\W_]{1,3}$")  # <= 3 chars mixing digits and letters: "C9", "1E", "N4"
# not printed on the figure: ids and id references, schema bookkeeping, style, and enumerations the parser chooses
_NON_TEXT_KEYS = {"id", "source", "target", "parent", "child", "group", "schema_version", "type", "style",
                  "shape", "kind", "layout", "value_source", "scale", "row", "col", "directed"}


def is_junk(token: str) -> bool:
    """an OCR fragment of <= 3 characters that mixes digits and letters (noise, not a label or a number)"""
    return bool(JUNK.match(token.strip()))


def clean_line(text: str) -> str:
    """drop junk fragments from a line; '' when nothing is left"""
    return " ".join(t for t in text.split() if not is_junk(t.strip(".,;:()[]")))


def ir_texts(ir: dict) -> list[str]:
    """every printed string and number in a TypeIR's content: labels, titles, conditions, times, values, units,
    axis labels and ends, cell / item / column texts, series names, x values. Left out: ids and id references,
    schema_version, type, style, and enumerations (shape, kind, layout, value_source, scale, directed, matrix row/col)."""
    out = []

    def walk(v, key=""):
        if key in _NON_TEXT_KEYS:
            return
        if key == "sets" and isinstance(v, list) and all(isinstance(x, str) for x in v):
            return  # venn regions[].sets = ids of the sets; the top-level sets[] objects (with labels) are walked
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


def _scalar(v) -> str | None:
    if isinstance(v, bool) or v is None:
        return None
    if isinstance(v, (int, float)):
        return str(int(v)) if float(v).is_integer() else str(v)
    if isinstance(v, str) and v.strip():
        return v.strip()
    return None


def ir_elements(ir: dict) -> list[list[str]]:
    """the IR's printed texts grouped by element, each element's fields in IR order (same texts as ir_texts):
    a dict (event, node, point, slice, cell, the figure itself) -> its own scalar fields, e.g. [label, time];
    a table row -> its cells; a list of plain strings or numbers inside a dict (items, categories, values,
    columns) -> one element per entry. Used by the composite rule of lambda_3: fields of one element may be
    joined, texts of different elements may not."""
    out: list[list[str]] = []

    def walk(v, key=""):
        if key in _NON_TEXT_KEYS:
            return
        if key == "sets" and isinstance(v, list) and all(isinstance(x, str) for x in v):
            return
        if isinstance(v, dict):
            own = []
            for k, x in v.items():
                if k in _NON_TEXT_KEYS:
                    continue
                s = _scalar(x)
                if s is not None:
                    own.append(s)
                elif isinstance(x, (dict, list)):
                    walk(x, k)
            if own:
                out.append(own)
        elif isinstance(v, list):
            if key == "rows" and v and all(isinstance(r, list) for r in v):
                for r in v:
                    cells = [s for s in (_scalar(c) for c in r) if s is not None]
                    if cells:
                        out.append(cells)
                return
            for x in v:
                s = _scalar(x)
                if s is not None:
                    out.append([s])
                elif isinstance(x, (dict, list)):
                    walk(x, key)

    walk({k: v for k, v in ir.items() if k not in _NON_TEXT_KEYS})
    return out
