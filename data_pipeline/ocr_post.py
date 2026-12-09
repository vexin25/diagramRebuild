"""S04.3 OCR post-processing: text_norm (ligature repair), reading order (XY-cut), figure_ocr.

Adds derived fields to each ocr/pages/<course>/<page>.json in place, never changing the raw OCR fields
(`text`, and `text`/`conf`/`bbox`/`poly` of each line):
  lines[i].text_norm   NFKC, whitespace collapsed, ligature splits repaired ("Syst em" -> "System", "fi rst" -> "first")
  lines[i].repairs     the joins made, e.g. [["Syst em", "System", "ligature"]] (only when there are any)
  order                line indices in reading order (recursive XY-cut over line bboxes)
  columns              largest number of side-by-side blocks the XY-cut found (any boxes side by side count)
  two_column           True when two of those blocks are running text side by side (>= 3 lines each,
                       median line width >= 15% of the page, vertical overlap >= 50%): a two-column page
  text_norm            text_norm of all lines in reading order, one line per row (search and matching use this)
  post                 {"version": POST_VERSION, ...}: rerunning with the same version skips the page

Ligature repair joins two adjacent tokens a, b of one line when all hold:
  - the boundary sits on a ligature glyph: a ends with, or b starts with, fi fl ff ffi ffl st ct ft tt Th;
  - a+b is a known word (count >= min_join_count in the corpus vocabulary: summaries and QA of index/segments.jsonl);
  - the split form "a b" is rare: corpus bigram count(a b) * split_ratio < count(a+b).
So "Syst em" is joined, "Best of" / "most important" are not.
Other word splits ("wi th", "estab lishes") are joined under stricter rules (kind "split"): a+b occurs >= min_split_count
times, "a b" is rare as above, and the rarer part occurs < 1/part_ratio as often as a+b (so "Ship ping", "in to" stay).

  noisy_page           >= conf_tiers.noisy_share of the lines have conf < conf_tiers.noisy_line (BM25 down-weights it)

figure_ocr: for every selected test-set figure, the page lines whose bbox lies inside the figure region (overlap of
the line box >= min_overlap of its own area; region = manifest bbox, 0-1000 units, padded like the crop).
No reading order is applied inside a figure: lines stay in OCR order with their bboxes (page px and crop px).
Written to index/ocr/figure_ocr.jsonl: test_id, page_id, region, noisy_page, lines (line index, text, text_norm,
conf, bbox, bbox_crop), counts per confidence tier; table figures also get `grid` (cells rebuilt by rows and
columns, see table_grid). Consumers pick their tier: lambda_3 coverage >= index (0.6), attr_fill evidence >= 0.8.

  .venv/bin/python -m data_pipeline.ocr_post [--config configs/ocr.yaml] [--force]
"""
from __future__ import annotations

import argparse
import collections
import csv
import json
import os
import re
import unicodedata

from src.common.config import load_config, resolve
from src.common.tracking import start_run

POST_VERSION = "post-4"
LIGS = ("ffi", "ffl", "fi", "fl", "ff", "st", "ct", "ft", "tt", "Th")
WORD = re.compile(r"[A-Za-z]+")
TOKEN = re.compile(r"\S+")


# ---------------------------------------------------------------- vocabulary
def _words(s: str) -> list[str]:
    return [w.lower() for w in WORD.findall(s)]


def build_vocab(segments_path: str, pairs: set[tuple[str, str]] | None = None) -> tuple[dict, dict]:
    """unigram counts over summaries + QA (lowercase); bigram counts only for the given candidate pairs"""
    uni, bi = collections.Counter(), collections.Counter()
    pairs = pairs or set()
    with open(segments_path, encoding="utf-8") as f:
        for line in f:
            s = json.loads(line)
            parts = [s.get("summary") or ""]
            for q in s.get("qa") or []:
                if isinstance(q, dict):
                    parts += [str(q.get(k) or "") for k in ("question", "answer", "explain")]
            for p in parts:
                ws = _words(p)
                uni.update(ws)
                if pairs:
                    for a, b in zip(ws, ws[1:]):
                        if (a, b) in pairs:
                            bi[(a, b)] += 1
    return dict(uni), {f"{a} {b}": n for (a, b), n in bi.items()}


def lig_boundary(a: str, b: str) -> bool:
    return any(a.endswith(l) for l in LIGS) or any(b.startswith(l) for l in LIGS)


def _core(tok: str) -> tuple[str, str, str]:
    """split leading/trailing punctuation: '(Syst' -> ('(', 'Syst', '')"""
    m = re.match(r"^(\W*)(.*?)(\W*)$", tok)
    return m.group(1), m.group(2), m.group(3)


def candidate_pairs(text: str) -> list[tuple[str, str]]:
    toks = TOKEN.findall(text)
    out = []
    for x, y in zip(toks, toks[1:]):
        a, b = _core(x)[1], _core(y)[1]
        if a.isalpha() and b.isalpha():
            out.append((a.lower(), b.lower()))
    return out


class Normalizer:
    def __init__(self, uni: dict, bi: dict, min_join_count: int = 5, split_ratio: int = 20,
                 min_split_count: int = 50, part_ratio: int = 50):
        self.uni, self.bi, self.min_join, self.ratio = uni, bi, min_join_count, split_ratio
        self.min_split, self.part_ratio = min_split_count, part_ratio

    def should_join(self, a: str, b: str) -> str:
        """'ligature', 'split' or '' (keep apart)"""
        if not (a.isalpha() and b.isalpha()):
            return ""
        j = (a + b).lower()
        n = self.uni.get(j, 0)
        if self.bi.get(f"{a.lower()} {b.lower()}", 0) * self.ratio >= n:
            return ""
        if lig_boundary(a, b):
            return "ligature" if n >= self.min_join else ""
        # other OCR word splits ("wi th", "estab lishes"): stricter, and one part must hardly be a word itself
        part = min(self.uni.get(a.lower(), 0), self.uni.get(b.lower(), 0))
        return "split" if n >= self.min_split and part * self.part_ratio < n else ""

    def __call__(self, text: str) -> tuple[str, list[list[str]]]:
        t = unicodedata.normalize("NFKC", text)
        t = re.sub(r"\s+", " ", t).strip()
        toks = t.split(" ") if t else []
        out, repairs = [], []
        for tok in toks:
            if out:
                p_pre, p_core, p_suf = _core(out[-1])
                pre, core, suf = _core(tok)
                kind = "" if p_suf or pre else self.should_join(p_core, core)
                if kind:
                    repairs.append([f"{p_core} {core}", p_core + core, kind])
                    out[-1] = p_pre + p_core + core + suf
                    continue
            out.append(tok)
        return " ".join(out), repairs


# ---------------------------------------------------------------- reading order
def _gaps(intervals: list[tuple[float, float]]) -> list[tuple[float, float, float]]:
    """empty stretches between merged intervals: (start, end, width)"""
    iv = sorted(intervals)
    out, cur_end = [], iv[0][1]
    for s, e in iv[1:]:
        if s > cur_end:
            out.append((cur_end, s, s - cur_end))
        cur_end = max(cur_end, e)
    return out


def xy_cut(boxes: list[list[int]], idx: list[int] | None = None, min_x_gap: float = 1.0,
           min_y_gap: float = 0.3, depth: int = 0, splits: list | None = None) -> tuple[list[int], int]:
    """recursive XY-cut. Picks, at each block, the widest gap relative to the median line height:
    a vertical gap (columns, read left to right) must be >= min_x_gap line heights, a horizontal gap
    >= min_y_gap. Leaves are ordered by rows (vertical-centre grouping), then x.
    Returns (order, max side-by-side columns found)."""
    idx = list(range(len(boxes))) if idx is None else idx
    if len(idx) <= 1:
        return idx, 1
    hs = sorted(boxes[i][3] - boxes[i][1] for i in idx)
    h = max(1, hs[len(hs) // 2])
    xg = [g for g in _gaps([(boxes[i][0], boxes[i][2]) for i in idx]) if g[2] >= min_x_gap * h]
    yg = [g for g in _gaps([(boxes[i][1], boxes[i][3]) for i in idx]) if g[2] >= min_y_gap * h]
    bx = max(xg, key=lambda g: g[2], default=None)
    by = max(yg, key=lambda g: g[2], default=None)
    if bx and (not by or bx[2] / h >= by[2] / h):
        # split at every qualifying vertical gap: side-by-side columns, left to right
        cuts = sorted(g[0] for g in xg)
        groups = [[] for _ in range(len(cuts) + 1)]
        for i in idx:
            k = sum(1 for c in cuts if boxes[i][0] >= c)
            groups[k].append(i)
        groups = [g for g in groups if g]
        if splits is not None:
            splits.append(groups)
        order, cols = [], len(groups)
        for g in groups:
            o, c = xy_cut(boxes, g, min_x_gap, min_y_gap, depth + 1, splits)
            order += o
            cols = max(cols, c)
        return order, cols
    if by:
        cut = (by[0] + by[1]) / 2
        top = [i for i in idx if (boxes[i][1] + boxes[i][3]) / 2 < cut]
        bot = [i for i in idx if (boxes[i][1] + boxes[i][3]) / 2 >= cut]
        if top and bot:
            o1, c1 = xy_cut(boxes, top, min_x_gap, min_y_gap, depth + 1, splits)
            o2, c2 = xy_cut(boxes, bot, min_x_gap, min_y_gap, depth + 1, splits)
            return o1 + o2, max(c1, c2)
    # leaf: rows by vertical centre (half a line height), then left to right
    rows, cur = [], []
    for i in sorted(idx, key=lambda i: (boxes[i][1] + boxes[i][3]) / 2):
        c = (boxes[i][1] + boxes[i][3]) / 2
        if cur and c - (boxes[cur[-1]][1] + boxes[cur[-1]][3]) / 2 > h / 2:
            rows.append(cur)
            cur = []
        cur.append(i)
    if cur:
        rows.append(cur)
    return [i for r in rows for i in sorted(r, key=lambda i: boxes[i][0])], 1


def two_column_text(boxes: list[list[int]], splits: list, W: int, min_lines: int = 3, min_width: float = 0.15,
                    min_overlap: float = 0.5) -> bool:
    """a vertical XY-cut whose blocks hold side-by-side running text: >= 2 blocks with >= min_lines lines of
    median width >= min_width of the page, vertically overlapping >= min_overlap of the shorter block"""
    for groups in splits:
        text = []
        for g in groups:
            ws = sorted(boxes[i][2] - boxes[i][0] for i in g)
            if len(g) >= min_lines and ws[len(ws) // 2] >= min_width * W:
                text.append((min(boxes[i][1] for i in g), max(boxes[i][3] for i in g)))
        for a in range(len(text)):
            for b in range(a + 1, len(text)):
                (t1, b1), (t2, b2) = text[a], text[b]
                ov = min(b1, b2) - max(t1, t2)
                if ov > 0 and ov >= min_overlap * min(b1 - t1, b2 - t2):
                    return True
    return False


# ---------------------------------------------------------------- figure_ocr
def figure_lines(page: dict, region_0_1000: list[int], pad: int, min_overlap: float) -> list[dict]:
    W, H = page["width"], page["height"]
    x1, y1, x2, y2 = region_0_1000
    rx1, ry1 = max(0, x1 - pad) * W / 1000, max(0, y1 - pad) * H / 1000
    rx2, ry2 = min(1000, x2 + pad) * W / 1000, min(1000, y2 + pad) * H / 1000
    out = []
    for i, l in enumerate(page["lines"]):  # OCR order: no reading order inside a figure, the bboxes carry the layout
        a, b, c, d = l["bbox"]
        iw, ih = min(c, rx2) - max(a, rx1), min(d, ry2) - max(b, ry1)
        area = max(1, (c - a) * (d - b))
        if iw > 0 and ih > 0 and iw * ih / area >= min_overlap:
            out.append(dict(line=i, text=l["text"], text_norm=l.get("text_norm", l["text"]), conf=l["conf"], bbox=l["bbox"],
                            bbox_crop=[int(max(a, rx1) - int(rx1)), int(max(b, ry1) - int(ry1)),
                                       int(min(c, rx2) - int(rx1)), int(min(d, ry2) - int(ry1))]))
    return out


def table_grid(lines: list[dict], min_conf: float = 0.6, full_share: float = 0.8, span_share: float = 0.5) -> dict:
    """rebuild table cells from line bboxes (bbox_crop): rows = lines whose vertical centres fall within half a line
    height of each other; column bands = merged x-ranges of the lines in the fullest rows (>= full_share of the most
    cells in any row), so a wide header does not merge columns; every line goes to the band it overlaps most and is
    marked as spanning when it covers >= span_share of the width of more than one band.
    Returns {n_rows, n_cols, cells: [[text_norm]], spans: [{row, cols, text}]}; a cell with two lines joins them."""
    ls = [l for l in lines if l["conf"] >= min_conf and l["text_norm"].strip()]
    if not ls:
        return dict(n_rows=0, n_cols=0, cells=[], spans=[])
    cy = lambda l: (l["bbox_crop"][1] + l["bbox_crop"][3]) / 2
    hs = sorted(l["bbox_crop"][3] - l["bbox_crop"][1] for l in ls)
    h = max(1, hs[len(hs) // 2])
    rows, cur = [], []
    for l in sorted(ls, key=cy):
        if cur and cy(l) - cy(cur[-1]) > h / 2:
            rows.append(cur)
            cur = []
        cur.append(l)
    rows.append(cur)
    most = max(len(r) for r in rows)
    full = [l for r in rows if len(r) >= full_share * most for l in r]
    iv = sorted((l["bbox_crop"][0], l["bbox_crop"][2]) for l in full)
    bands = [list(iv[0])]
    for a, b in iv[1:]:
        if a <= bands[-1][1]:
            bands[-1][1] = max(bands[-1][1], b)
        else:
            bands.append([a, b])
    cells = [["" for _ in bands] for _ in rows]
    spans = []
    for ri, r in enumerate(rows):
        for l in sorted(r, key=lambda l: l["bbox_crop"][0]):
            a, b = l["bbox_crop"][0], l["bbox_crop"][2]
            ov = [max(0, min(b, x2) - max(a, x1)) for x1, x2 in bands]
            if not any(ov):  # outside every band: nearest band by centre
                c = min(range(len(bands)), key=lambda k: abs((a + b) / 2 - (bands[k][0] + bands[k][1]) / 2))
            else:
                c = max(range(len(bands)), key=lambda k: ov[k])
            cells[ri][c] = (cells[ri][c] + " " + l["text_norm"]).strip()
            multi = [k for k, o in enumerate(ov) if o >= span_share * max(1, bands[k][1] - bands[k][0])]
            if len(multi) > 1:
                spans.append(dict(row=ri, cols=multi, text=l["text_norm"]))
    return dict(n_rows=len(rows), n_cols=len(bands), cells=cells, spans=spans)


# ---------------------------------------------------------------- driver
def page_files(cfg) -> list[str]:
    pages = [x.strip() for x in open(os.path.join(resolve(cfg["ocr"]["list_dir"]), "testset_pages.txt"), encoding="utf-8")
             if x.strip()]
    root = resolve(cfg["ocr"]["out_dir"])
    return [os.path.join(root, p.rsplit("_", 1)[0], f"{p}.json") for p in pages]


def load_vocab(cfg, files: list[str]) -> tuple[dict, dict]:
    pc = cfg["ocr_post"]
    path = resolve(pc["vocab_cache"])
    pairs = set()
    for f in files:
        for l in json.load(open(f, encoding="utf-8"))["lines"]:
            pairs.update(candidate_pairs(unicodedata.normalize("NFKC", l["text"])))
    if os.path.exists(path):
        v = json.load(open(path, encoding="utf-8"))
        if all(f"{a} {b}" in v["bigram_checked"] for a, b in pairs):
            return v["unigram"], v["bigram"]
    print(f"building vocabulary from {pc['vocab_source']} ({len(pairs)} candidate pairs) ...", flush=True)
    uni, bi = build_vocab(resolve(pc["vocab_source"]), pairs)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    json.dump(dict(unigram=uni, bigram=bi, bigram_checked=sorted(f"{a} {b}" for a, b in pairs)),
              open(path, "w", encoding="utf-8"))
    return uni, bi


def process_page(page: dict, norm: Normalizer, pc: dict) -> dict:
    n_rep = 0
    for l in page["lines"]:
        l["text_norm"], rep = norm(l["text"])
        if rep:
            l["repairs"] = rep
            n_rep += len(rep)
        else:
            l.pop("repairs", None)
    boxes, splits = [l["bbox"] for l in page["lines"]], []
    order, cols = xy_cut(boxes, min_x_gap=pc["min_x_gap"], min_y_gap=pc["min_y_gap"], splits=splits)
    page["order"], page["columns"] = order, cols
    page["two_column"] = two_column_text(boxes, splits, page["width"])
    page["text_norm"] = "\n".join(page["lines"][i]["text_norm"] for i in order)
    t = pc["conf_tiers"]
    low = sum(1 for l in page["lines"] if l["conf"] < t["noisy_line"])
    page["noisy_page"] = bool(page["lines"]) and low >= t["noisy_share"] * len(page["lines"])
    kinds = collections.Counter(r[2] for l in page["lines"] for r in l.get("repairs", []))
    page["post"] = dict(version=POST_VERSION, repairs=n_rep, repairs_ligature=kinds["ligature"], repairs_split=kinds["split"], order_changed=order != list(range(len(order))))
    return page


def write_atomic(path, obj):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False)
    os.replace(tmp, path)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--config", default="configs/ocr.yaml")
    ap.add_argument("--set", action="append", default=[])
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    cfg = load_config(a.config, a.set)
    pc = cfg["ocr_post"]
    files = page_files(cfg)
    with start_run("ocr_post", cfg) as tr:
        norm = Normalizer(*load_vocab(cfg, files), min_join_count=pc["min_join_count"], split_ratio=pc["split_ratio"],
                          min_split_count=pc["min_split_count"], part_ratio=pc["part_ratio"])
        st = collections.Counter()
        pages = {}
        for f in files:
            p = json.load(open(f, encoding="utf-8"))
            if a.force or (p.get("post") or {}).get("version") != POST_VERSION:
                p = process_page(p, norm, pc)
                write_atomic(f, p)
                st["processed"] += 1
            pages[p["page_id"]] = p
            st["pages"] += 1
            st["repairs"] += p["post"]["repairs"]
            st["repairs_ligature"] += p["post"]["repairs_ligature"]
            st["repairs_split"] += p["post"]["repairs_split"]
            st["pages_with_repairs"] += p["post"]["repairs"] > 0
            st["pages_multi_block"] += p["columns"] >= 2
            st["pages_two_column_text"] += p["two_column"]
            st["pages_order_changed"] += p["post"]["order_changed"]
            st["lines"] += len(p["lines"])
            t = pc["conf_tiers"]
            st["lines_below_index_conf"] += sum(1 for l in p["lines"] if l["conf"] < t["index"])
            st["lines_below_evidence_conf"] += sum(1 for l in p["lines"] if l["conf"] < t["evidence"])
            st["noisy_pages"] += p["noisy_page"]
        # figure_ocr
        man = [r for r in csv.DictReader(open(resolve(cfg["ocr"]["lists"]["testset"]["manifest"]), encoding="utf-8-sig"))
               if r["status"] == "selected"]
        out = resolve(pc["figure_ocr"])
        n_empty = 0
        with open(out, "w", encoding="utf-8") as f:
            for r in man:
                pid = os.path.splitext(os.path.basename(r["slide_path"]))[0]
                region = [int(r[k]) for k in ("bbox_x1", "bbox_y1", "bbox_x2", "bbox_y2")]
                ls = figure_lines(pages[pid], region, pc["figure_pad"], pc["figure_min_overlap"])
                t = pc["conf_tiers"]
                n_index = sum(1 for l in ls if l["conf"] >= t["index"])
                n_empty += not n_index
                rec = dict(test_id=r["test_id"], type=r["type"], page_id=pid, chunk_id=pages[pid]["chunk_id"],
                           region_0_1000=region, noisy_page=pages[pid]["noisy_page"], n_lines=len(ls),
                           n_lines_index=n_index, n_lines_evidence=sum(1 for l in ls if l["conf"] >= t["evidence"]),
                           conf_tiers=dict(index=t["index"], evidence=t["evidence"]), lines=ls)
                if r["type"] == "table":
                    rec["grid"] = table_grid(ls, t["index"])
                    st["table_grids"] += 1
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        st["figures"] = len(man)
        st["figures_without_text"] = n_empty
        tr.log_metrics(dict(st))
    print(dict(st))


if __name__ == "__main__":
    main()
