"""lambda_3 OCR coverage: the share of a figure's OCR text that a TypeIR accounts for.

coverage(ir, figure) uses the figure_ocr record of the figure (index/ocr/figure_ocr.jsonl): lines with
conf >= conf_tiers.index, junk fragments removed, and (exclude_ticks=True, charts) axis tick labels left out.

Axis ticks (axis_ticks): lines that hold only a number (canon_number parses them: 0, 20%, $5k, 1990 ...) and that
form a run of >= MIN_TICKS lines along one axis: aligned (same vertical centre for an x axis; same left edge, centre
or right edge for a y axis, within half a median line height) and equally spaced (every gap between neighbours
within SPACING_TOL of the median gap).

A line is covered when some IR text matches it with match_text(mode="auto") (labels within edit distance 1,
numbers and dates exact), or when the line is one row of a multi-line IR label (its normalized text, >= 3
characters, is a part of that label's normalized text).

lambda_3 is computed for structure figures only (STRUCTURE_TYPES: 7 structure types + table), with every line counted
(no tick rule). For charts (bar/line/pie) coverage() with the tick rule is reported as a diagnostic, not used as
lambda_3 (lambda3() returns None for them).
Returns {coverage, n_lines, covered, uncovered: [texts], ticks: [texts left out]}; coverage is None when the
figure has no usable text.
"""
from __future__ import annotations

from src.common.ocr_text import clean_line, ir_texts
from src.common.textmatch import canon_number, match_text, norm

STRUCTURE_TYPES = ("flowchart", "architecture", "hierarchy", "timeline", "cycle", "matrix", "venn", "table")
CHART_TYPES = ("bar_chart", "line_chart", "pie_chart")
MIN_TICKS = 3
SPACING_TOL = 0.2


def _box(l: dict) -> list[int]:
    return l.get("bbox_crop") or l["bbox"]


def axis_ticks(lines: list[dict]) -> set[int]:
    """indices (into `lines`) of axis tick labels"""
    num = [i for i, l in enumerate(lines) if canon_number(l["text_norm"]) is not None]
    if len(num) < MIN_TICKS:
        return set()
    hs = sorted(_box(lines[i])[3] - _box(lines[i])[1] for i in num)
    tol = max(1.0, hs[len(hs) // 2] / 2)
    cx = lambda i: (_box(lines[i])[0] + _box(lines[i])[2]) / 2
    cy = lambda i: (_box(lines[i])[1] + _box(lines[i])[3]) / 2
    # (alignment key, position along the axis): x axis = same row; y axis = same left / centre / right edge
    axes = [(cy, cx), (lambda i: _box(lines[i])[0], cy), (cx, cy), (lambda i: _box(lines[i])[2], cy)]
    ticks: set[int] = set()
    for key, pos in axes:
        for group in _clusters(num, key, tol):
            if len(group) < MIN_TICKS:
                continue
            ps = sorted(pos(i) for i in group)
            gaps = [b - a for a, b in zip(ps, ps[1:])]
            med = sorted(gaps)[len(gaps) // 2]
            if med > 0 and all(abs(g - med) <= SPACING_TOL * med for g in gaps):
                ticks.update(group)
    return ticks


def _clusters(idx: list[int], key, tol: float) -> list[list[int]]:
    out, cur = [], []
    for i in sorted(idx, key=key):
        if cur and key(i) - key(cur[-1]) > tol:
            out.append(cur)
            cur = []
        cur.append(i)
    if cur:
        out.append(cur)
    return out


def line_covered(line: str, texts: list[str], normed: list[str]) -> bool:
    n = norm(line)
    if not n:
        return False
    for t, tn in zip(texts, normed):
        if match_text(line, t, "auto"):
            return True
        if len(n) >= 3 and n in tn and not n.isdigit():
            return True
    return False


def coverage(ir: dict, figure: dict, min_conf: float = 0.6, exclude_ticks: bool = True) -> dict:
    texts = ir_texts(ir)
    normed = [norm(t) for t in texts]
    lines = []
    for l in figure["lines"]:
        if l["conf"] >= min_conf:
            t = clean_line(l["text_norm"])
            if norm(t):
                lines.append(dict(l, text_norm=t))
    ticks = axis_ticks(lines) if exclude_ticks else set()
    keep = [l["text_norm"] for i, l in enumerate(lines) if i not in ticks]
    hit = [line_covered(t, texts, normed) for t in keep]
    return dict(coverage=round(sum(hit) / len(keep), 4) if keep else None, n_lines=len(keep), covered=sum(hit),
                uncovered=[t for t, h in zip(keep, hit) if not h], ticks=[lines[i]["text_norm"] for i in sorted(ticks)])


def lambda3(ir: dict, figure: dict, min_conf: float = 0.6, tick_exempt_types: tuple = STRUCTURE_TYPES) -> float | None:
    """lambda_3 for structure figures; None for charts (their coverage is a diagnostic only) or without text.
    The axis tick rule applies to charts only: every structure type is in tick_exempt_types, so no line of a
    structure figure is left out (timeline years, table numbers and step numbers are content)."""
    if figure.get("type") not in STRUCTURE_TYPES:
        return None
    return coverage(ir, figure, min_conf, exclude_ticks=figure.get("type") not in tick_exempt_types)["coverage"]
