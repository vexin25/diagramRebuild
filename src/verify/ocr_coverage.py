"""lambda_3 OCR coverage: the share of a figure's OCR text that a TypeIR accounts for.

coverage(ir, figure) uses the figure_ocr record of the figure (index/ocr/figure_ocr.jsonl): lines with
conf >= conf_tiers.index, junk fragments removed, and (exclude_ticks=True, charts) axis tick labels left out.

Axis ticks (axis_ticks): lines that hold only a number (canon_number parses them: 0, 20%, $5k, 1990 ...) and that
form a run of >= MIN_TICKS lines along one axis: aligned (same vertical centre for an x axis; same left edge, centre
or right edge for a y axis, within half a median line height) and equally spaced (every gap between neighbours
within SPACING_TOL of the median gap).

Lines of <= 2 characters without a digit ("is", "A") are not counted at all (rule 3). A counted line is covered by
  match      match_text(mode="auto") against one IR text (labels within edit distance 1, numbers and dates exact);
  composite  rule 1: two or more consecutive fields of one IR element joined in IR order ("Qinshan I- 1991" =
             label "Qinshan I" + time "1991"); texts of different elements are never joined;
  fragment   rule 2: a part of one IR text that starts and ends on whole words or numbers, >= 4 characters, with
             any number in it identical ("(19.6%)" in "Official Fan Club (19.6%)").
coverage() reports which rule covered each line (by_rule), so a rule that is too loose shows up.

lambda_3 is computed for structure figures only (STRUCTURE_TYPES: 7 structure types + table), with every line counted
(no tick rule). For charts (bar/line/pie) coverage() with the tick rule is reported as a diagnostic, not used as
lambda_3 (lambda3() returns None for them).
Returns {coverage, n_lines, covered, uncovered: [texts], ticks: [texts left out]}; coverage is None when the
figure has no usable text.
"""
from __future__ import annotations

import re
import unicodedata

from src.common.ocr_text import clean_line, ir_elements, ir_texts
from src.common.textmatch import canon_number, match_text, norm

STRUCTURE_TYPES = ("flowchart", "architecture", "hierarchy", "timeline", "cycle", "matrix", "venn", "table")
CHART_TYPES = ("bar_chart", "line_chart", "pie_chart")
MIN_TICKS = 3
FRAGMENT_MIN_LEN = 4
SHORT_MAX = 2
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


_TOK = re.compile(r"\d+(?:[.,:/]\d+)*|[^\W\d_]+")


def tokens(s: str) -> list[str]:
    """whole words and whole numbers (a number keeps its inner . , : /), lowercase, punctuation dropped"""
    return _TOK.findall(unicodedata.normalize("NFKC", str(s)).lower())


def composite_match(line: str, elements: list[list[str]]) -> bool:
    """rule 1: the line is two or more consecutive fields of ONE element joined in IR order (label + time ...)"""
    for fields in elements:
        for i in range(len(fields)):
            for j in range(i + 2, len(fields) + 1):
                if match_text(line, " ".join(fields[i:j]), "label"):
                    return True
    return False


def fragment_match(line: str, ir_tokens: list[list[str]]) -> bool:
    """rule 2: the line is a part of one IR text that starts and ends on whole words / numbers: with spaces and
    punctuation ignored it equals a run of consecutive IR tokens joined; >= FRAGMENT_MIN_LEN characters; tokens
    compare exactly, so any number in it must be the same number"""
    lj = "".join(tokens(line))  # spaces ignored: OCR often drops them ("YourVisitors"), word edges still required
    if len(lj) < FRAGMENT_MIN_LEN:
        return False
    for t in ir_tokens:
        for k in range(len(t)):
            run = ""
            for m in range(k, len(t)):
                run += t[m]
                if run == lj:
                    return True
                if len(run) >= len(lj) or not lj.startswith(run):
                    break
    return False


def too_short(line: str) -> bool:
    """rule 3: <= SHORT_MAX characters (after normalization) and no digit: not counted at all"""
    n = norm(line)
    return len(n) <= SHORT_MAX and not any(ch.isdigit() for ch in n)


def line_rule(line: str, texts: list[str], elements: list[list[str]], ir_tokens: list[list[str]]) -> str | None:
    """which rule covers the line: 'match' (match_text against one IR text), 'composite', 'fragment'; else None"""
    if not norm(line):
        return None
    if any(match_text(line, t, "auto") for t in texts):
        return "match"
    if composite_match(line, elements):
        return "composite"
    if fragment_match(line, ir_tokens):
        return "fragment"
    return None


def coverage(ir: dict, figure: dict, min_conf: float = 0.6, exclude_ticks: bool = True) -> dict:
    texts, elements = ir_texts(ir), ir_elements(ir)
    ir_tokens = [tokens(t) for t in texts]
    lines = []
    for l in figure["lines"]:
        if l["conf"] >= min_conf:
            t = clean_line(l["text_norm"])
            if norm(t):
                lines.append(dict(l, text_norm=t))
    short = [l["text_norm"] for l in lines if too_short(l["text_norm"])]
    lines = [l for l in lines if not too_short(l["text_norm"])]
    ticks = axis_ticks(lines) if exclude_ticks else set()
    keep = [l["text_norm"] for i, l in enumerate(lines) if i not in ticks]
    rule = [line_rule(t, texts, elements, ir_tokens) for t in keep]
    by_rule = {k: [t for t, r in zip(keep, rule) if r == k] for k in ("match", "composite", "fragment")}
    n_cov = sum(1 for r in rule if r)
    return dict(coverage=round(n_cov / len(keep), 4) if keep else None, n_lines=len(keep), covered=n_cov,
                uncovered=[t for t, r in zip(keep, rule) if not r], by_rule=by_rule, short=short,
                ticks=[lines[i]["text_norm"] for i in sorted(ticks)])


def lambda3(ir: dict, figure: dict, min_conf: float = 0.6, tick_exempt_types: tuple = STRUCTURE_TYPES) -> float | None:
    """lambda_3 for structure figures; None for charts (their coverage is a diagnostic only) or without text.
    The axis tick rule applies to charts only: every structure type is in tick_exempt_types, so no line of a
    structure figure is left out (timeline years, table numbers and step numbers are content)."""
    if figure.get("type") not in STRUCTURE_TYPES:
        return None
    return coverage(ir, figure, min_conf, exclude_ticks=figure.get("type") not in tick_exempt_types)["coverage"]
