"""Text matching shared by OCR evidence checks (lambda_3 OCR coverage, attr_fill evidence).

match_text(a, b, mode):
  both sides: NFKC, lowercase, spaces and punctuation removed ("Sign-in" == "sign in").
  mode "label"   edit distance <= 1 (only when the shorter side has >= FUZZY_MIN_LEN characters; shorter labels must
                 match exactly), and the digits inside must be identical ("Q3 2014" never matches "Q3 2018").
  mode "number"  exact on the canonical number: thousands separators, currency signs and spaces dropped, the decimal
                 point kept ("1,000" == "1000", "$1.5M" != "15M", "45 %" == "45%"). A unit suffix (% k m b) written
                 on one side only still matches (IR value 45 with unit "%" vs OCR "45%"); two different units do not.
  mode "date"    exact on the canonical date: month names to numbers, separators dropped ("Jan 2014" == "01/2014").
  mode "auto"    date if either side parses as a date, number if both are numeric, else label.
"""
from __future__ import annotations

import re
import unicodedata

FUZZY_MIN_LEN = 4
_PUNCT = re.compile(r"[\W_]+", re.UNICODE)
_DIGITS = re.compile(r"\d+")
_NUM = re.compile(r"^[\s$€£¥+\-−(]*(\d[\d,\s]*(?:\.\d+)?|\.\d+)\s*([%kmbKMB]?)\s*\)?$")
MONTHS = {m: i + 1 for i, m in enumerate("jan feb mar apr may jun jul aug sep oct nov dec".split())}
_DATE_PARTS = re.compile(r"q[1-4](?![a-z0-9])|h[12](?![a-z0-9])|[a-z]+|\d+")


def norm(s: str) -> str:
    return _PUNCT.sub("", unicodedata.normalize("NFKC", str(s)).lower())


def canon_number(s: str) -> str | None:
    t = unicodedata.normalize("NFKC", str(s)).strip().replace("−", "-")
    neg = t.lstrip().startswith(("-", "(")) and any(ch.isdigit() for ch in t)
    m = _NUM.match(t)
    if not m:
        return None
    num = m.group(1).replace(",", "").replace(" ", "")
    if num.startswith("."):
        num = "0" + num
    if "." in num:
        num = num.rstrip("0").rstrip(".")
    ip, _, fp = num.partition(".")
    num = (ip.lstrip("0") or "0") + ("." + fp if fp else "")
    return ("-" if neg else "") + num + m.group(2).lower()


def _split_unit(c: str) -> tuple[str, str]:
    return (c[:-1], c[-1]) if c and c[-1] in "%kmb" else (c, "")


def canon_date(s: str) -> str | None:
    """'March 2014', '2014-03', '03/2014', 'Q1 2015', '2014' -> parts joined by '-'; None when not date-like"""
    t = unicodedata.normalize("NFKC", str(s)).lower()
    parts = _DATE_PARTS.findall(t)
    if not parts or len(parts) > 3:
        return None
    out, has_year = [], False
    for p in parts:
        if p.isdigit():
            if len(p) == 4 and 1000 <= int(p) <= 2999:
                has_year = True
            elif not (1 <= int(p) <= 31):
                return None
            out.append(str(int(p)))
        elif p[:3] in MONTHS:
            out.append(str(MONTHS[p[:3]]))
        elif re.fullmatch(r"q[1-4]|h[12]|fy", p):
            out.append(p)
        else:
            return None
    return "-".join(out) if has_year else None


def edit_distance_le1(a: str, b: str) -> bool:
    if a == b:
        return True
    if abs(len(a) - len(b)) > 1:
        return False
    if len(a) > len(b):
        a, b = b, a
    i = 0
    while i < len(a) and a[i] == b[i]:
        i += 1
    if len(a) == len(b):
        return a[i + 1:] == b[i + 1:]
    return a[i:] == b[i + 1:]


def match_text(a: str, b: str, mode: str = "auto") -> bool:
    if mode == "auto":
        if canon_date(a) and canon_date(b):
            mode = "date"
        elif canon_number(a) is not None and canon_number(b) is not None:
            mode = "number"
        else:
            mode = "label"
    if mode == "number":
        x, y = canon_number(a), canon_number(b)
        if x is None or y is None:
            return False
        (xv, xu), (yv, yu) = _split_unit(x), _split_unit(y)
        return xv == yv and (xu == yu or not xu or not yu)
    if mode == "date":
        x, y = canon_date(a), canon_date(b)
        return x is not None and x == y if (x and y) else norm(a) == norm(b) != ""
    if mode != "label":
        raise ValueError(f"unknown mode {mode!r}")
    x, y = norm(a), norm(b)
    if not x or not y:
        return False
    if _DIGITS.findall(x) != _DIGITS.findall(y):
        return False
    if min(len(x), len(y)) < FUZZY_MIN_LEN:
        return x == y
    return edit_distance_le1(x, y)
