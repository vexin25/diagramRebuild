"""lambda_3 OCR coverage: the share of a figure's OCR text that a TypeIR accounts for.

coverage(ir, figure) uses the figure_ocr record of the figure (index/ocr/figure_ocr.jsonl): lines with
conf >= conf_tiers.index, junk fragments removed. A line is covered when some IR text matches it with
match_text(mode="auto") (labels within edit distance 1, numbers and dates exact), or when the line is one row of
a multi-line IR label (its normalized text, >= 3 characters, is a part of that label's normalized text).
Returns {coverage, n_lines, covered, uncovered: [line texts]}; coverage is None when the figure has no usable text.
"""
from __future__ import annotations

from src.common.ocr_text import clean_line, ir_texts
from src.common.textmatch import match_text, norm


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


def coverage(ir: dict, figure: dict, min_conf: float = 0.6) -> dict:
    texts = ir_texts(ir)
    normed = [norm(t) for t in texts]
    lines = [clean_line(l["text_norm"]) for l in figure["lines"] if l["conf"] >= min_conf]
    lines = [l for l in lines if norm(l)]
    cov = [l for l in lines if line_covered(l, texts, normed)]
    unc = [l for l in lines if l not in cov]
    return dict(coverage=round(len(cov) / len(lines), 4) if lines else None, n_lines=len(lines), covered=len(cov),
                uncovered=unc)
