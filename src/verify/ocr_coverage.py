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
  fragment   rule 2, rebuild the whole label: lines that are whole-word parts of one IR text (spaces ignored,
             numbers exact), stacked next to each other inside the label (overlapping horizontally, vertical gap
             <= 1 line height), together covering >= 80% of the IR text's characters and at least two of its
             words, are covered together ("Registration" / "Process" = "Registration Process"). A single
             word on its own, or pieces that do not add up to 80%, are not covered.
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
FRAGMENT_COVER = 0.8   # rule 2: stacked fragments must cover >= 80% of the IR text's characters ...
STACK_GAP = 1.0        # ... and lie in one label: vertical gap <= 1 line height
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


def fragment_spans(line: str, ir_tokens: list[str]) -> list[tuple[int, int]]:
    """token ranges [k, m) of one IR text that the line equals, on whole-word / whole-number edges, with spaces and
    punctuation ignored (OCR often drops spaces: "YourVisitors"); tokens compare exactly, so numbers stay exact"""
    lj = "".join(tokens(line))
    out = []
    if not lj:
        return out
    for k in range(len(ir_tokens)):
        run = ""
        for m in range(k, len(ir_tokens)):
            run += ir_tokens[m]
            if run == lj:
                out.append((k, m + 1))
                break
            if len(run) >= len(lj) or not lj.startswith(run):
                break
    return out


def stacked(a: list[int], b: list[int]) -> bool:
    """two line boxes in one label: they overlap horizontally (or are centred within a line height of each other)
    and the vertical gap between them is at most STACK_GAP line heights"""
    h = max(1, min(a[3] - a[1], b[3] - b[1]))
    x_overlap = min(a[2], b[2]) - max(a[0], b[0])
    centred = abs((a[0] + a[2]) / 2 - (b[0] + b[2]) / 2) <= h
    gap = max(a[1], b[1]) - min(a[3], b[3])
    return (x_overlap > 0 or centred) and gap <= STACK_GAP * h


def fragment_groups(lines: list[dict], idx: list[int], ir_tokens: list[list[str]]) -> dict[int, tuple[int, list[int]]]:
    """rule 2, rebuild a whole label: for each IR text, the candidate lines (each one a whole-word part of it) that
    are stacked next to each other form groups; a group counts when together its lines cover >= FRAGMENT_COVER of
    the IR text's characters and at least two of its words. Returns line index -> (IR text index, group lines)."""
    out: dict[int, tuple[int, list[int]]] = {}
    for ti, tt in enumerate(ir_tokens):
        if len(tt) < 2:
            continue
        cand = {i: fragment_spans(lines[i]["text_norm"], tt) for i in idx if i not in out}
        cand = {i: sp for i, sp in cand.items() if sp}
        if not cand:
            continue
        left, total = set(cand), sum(len(t) for t in tt)
        while left:  # connected components of the "stacked" relation
            comp, todo = [], [left.pop()]
            while todo:
                i = todo.pop()
                comp.append(i)
                nb = [j for j in left if stacked(_box(lines[i]), _box(lines[j]))]
                for j in nb:
                    left.discard(j)
                    todo.append(j)
            words = set()
            for i in comp:
                for k, m in cand[i]:
                    words.update(range(k, m))
            covered = sum(len(tt[w]) for w in words)
            if len(words) >= 2 and covered >= FRAGMENT_COVER * total:
                for i in comp:
                    out[i] = (ti, sorted(comp))
    return out


def too_short(line: str) -> bool:
    """rule 3: <= SHORT_MAX characters (after normalization) and no digit: not counted at all"""
    n = norm(line)
    return len(n) <= SHORT_MAX and not any(ch.isdigit() for ch in n)


def line_rule(line: str, texts: list[str], elements: list[list[str]]) -> str | None:
    """'match' (match_text against one IR text) or 'composite' (rule 1); rule 2 needs the neighbouring lines and
    is applied in coverage()"""
    if not norm(line):
        return None
    if any(match_text(line, t, "auto") for t in texts):
        return "match"
    if composite_match(line, elements):
        return "composite"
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
    keep = [i for i in range(len(lines)) if i not in ticks]
    rule = {i: line_rule(lines[i]["text_norm"], texts, elements) for i in keep}
    groups = fragment_groups(lines, [i for i in keep if not rule[i]], ir_tokens)
    for i in groups:
        rule[i] = "fragment"
    by_rule = {k: [lines[i]["text_norm"] for i in keep if rule[i] == k] for k in ("match", "composite", "fragment")}
    seen, frag_groups = set(), []
    for i, (ti, comp) in groups.items():
        if (ti, tuple(comp)) not in seen:
            seen.add((ti, tuple(comp)))
            frag_groups.append(dict(ir_text=texts[ti], lines=[lines[j]["text_norm"] for j in comp]))
    n_cov = sum(1 for i in keep if rule[i])
    return dict(coverage=round(n_cov / len(keep), 4) if keep else None, n_lines=len(keep), covered=n_cov,
                uncovered=[lines[i]["text_norm"] for i in keep if not rule[i]], by_rule=by_rule,
                fragment_groups=frag_groups, short=short, ticks=[lines[i]["text_norm"] for i in sorted(ticks)])


def lambda3(ir: dict, figure: dict, min_conf: float = 0.6, tick_exempt_types: tuple = STRUCTURE_TYPES) -> float | None:
    """lambda_3 for structure figures; None for charts (their coverage is a diagnostic only) or without text.
    The axis tick rule applies to charts only: every structure type is in tick_exempt_types, so no line of a
    structure figure is left out (timeline years, table numbers and step numbers are content)."""
    if figure.get("type") not in STRUCTURE_TYPES:
        return None
    return coverage(ir, figure, min_conf, exclude_ticks=figure.get("type") not in tick_exempt_types)["coverage"]
