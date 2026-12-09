"""S04.4 OCR spot check: sample pages and write a review sheet.

Strata (each page from a different course, fixed seed):
  two_column   ocr_post found side-by-side running text (reading order matters)
  low_conf     page mean conf < low_page_conf, or >= low_line_share of its lines below ocr_post.min_conf
  ligature     at least one ligature repair in text_norm (tag "split": other word-split repairs on the page)
  table        the page holds a test-set table figure (the review also shows its rebuilt grid)
An existing s04_4_review.csv is kept: its pages stay (with whatever was filled in) and only missing strata are added.
Other tags shown for each page: cjk (Chinese text), table / figure types of test figures on the page.

Writes index/ocr/s04_4_review.md (slide image, text_norm in reading order with low-confidence lines marked,
the repairs, the raw OCR text) and index/ocr/s04_4_review.csv (one row per page, columns to fill in).

  .venv/bin/python -m eval.ocr_review_sample [--n-per 10]
"""
from __future__ import annotations

import argparse
import collections
import csv
import json
import os
import random
import re

from src.common.config import load_config, resolve

CJK = re.compile(r"[一-鿿]")
KNOWN_LIMITS = [
    "上下顛倒的軸標籤：文字方向分類重跑後仍有少數年份讀成倒轉的字串，例如 p19（16340_011）的 1980、1982 讀成 `0861`、`2860`"
    "（同頁 1984–2014 已正確）。維持現狀，不另做後處理。",
    "沿圓弧彎曲的文字讀不到，例如 BM-cycle-046（8882_012）環上的六段文字；這類圖的 figure_ocr 沒有文字。",
    "斷字修復只合併語料中有依據的情形；兩段都是常見單字時保留原樣（例如 `Ship ping`、`Ch ange`）。",
]


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--config", default="configs/ocr.yaml")
    ap.add_argument("--n-per", type=int, default=10)
    ap.add_argument("--low-page-conf", type=float, default=0.75)
    ap.add_argument("--low-line-share", type=float, default=0.2)
    ap.add_argument("--n-table", type=int, default=5, help="extra pages holding test-set table figures")
    ap.add_argument("--resample", action="store_true", help="ignore the pages already in s04_4_review.csv")
    a = ap.parse_args()
    cfg = load_config(a.config)
    tiers = cfg["ocr_post"]["conf_tiers"]
    min_conf = tiers["noisy_line"]   # "low confidence line" for sampling (0.5, as in the first sample)
    mark_conf = tiers["index"]       # lines below this are marked: they are left out of the index
    out_dir = resolve(cfg["ocr"]["list_dir"])
    pages = [x.strip() for x in open(os.path.join(out_dir, "testset_pages.txt"), encoding="utf-8") if x.strip()]
    root = resolve(cfg["ocr"]["out_dir"])
    figs = collections.defaultdict(list)
    for r in csv.DictReader(open(resolve(cfg["ocr"]["lists"]["testset"]["manifest"]), encoding="utf-8-sig")):
        if r["status"] == "selected":
            figs[os.path.splitext(os.path.basename(r["slide_path"]))[0]].append(r["type"])
    P = {}
    for pid in pages:
        p = json.load(open(os.path.join(root, pid.rsplit("_", 1)[0], f"{pid}.json"), encoding="utf-8"))
        low = sum(1 for l in p["lines"] if l["conf"] < min_conf)
        tags = []
        if p.get("two_column"):
            tags.append("two_column")
        if (p["mean_conf"] or 0) < a.low_page_conf or low >= a.low_line_share * max(1, len(p["lines"])):
            tags.append("low_conf")
        if p["post"]["repairs_ligature"]:
            tags.append("ligature")
        if p["post"]["repairs_split"]:
            tags.append("split")
        if CJK.search(p["text"]):
            tags.append("cjk")
        if "table" in figs.get(pid, []):
            tags.append("table")
        if "testset_orient" in (p["engine"].get("merges") or []):
            tags.append("orient")
        if p.get("noisy_page"):
            tags.append("noisy")
        P[pid] = dict(page=p, tags=tags, low=low)
    rng = random.Random(int(cfg["seed"]))
    chosen, used_courses = [], set()
    csv_path = os.path.join(out_dir, "s04_4_review.csv")
    kept_rows = {}
    if os.path.exists(csv_path) and not a.resample:  # keep the pages (and anything filled in) of the earlier sample
        for r in csv.DictReader(open(csv_path, encoding="utf-8-sig")):
            kept_rows[r["page_id"]] = r
            chosen.append((r["page_id"], r["stratum"]))
            used_courses.add(r["page_id"].rsplit("_", 1)[0])
    want = [(s, a.n_per) for s in ("two_column", "low_conf", "ligature")] + [("table", a.n_table)]
    for stratum, n_want in want:
        have = sum(1 for _, s in chosen if s == stratum)
        if have >= n_want:
            continue
        pool = sorted(pid for pid, v in P.items() if stratum in v["tags"])
        rng.shuffle(pool)
        k = 0
        for pid in pool:
            c = pid.rsplit("_", 1)[0]
            if c in used_courses or pid in {x for x, _ in chosen}:
                continue
            chosen.append((pid, stratum))
            used_courses.add(c)
            k += 1
            if have + k == n_want:
                break
    grids = collections.defaultdict(list)
    for l in open(resolve(cfg["ocr_post"]["figure_ocr"]), encoding="utf-8"):
        r = json.loads(l)
        if r.get("grid"):
            grids[r["page_id"]].append((r["test_id"], r["grid"]))
    md = [f"# S04.4 OCR 人工抽查（{len(chosen)} 頁）", "",
          f"由 `python -m eval.ocr_review_sample` 產生（seed {cfg['seed']}）。三個抽樣層各 {a.n_per} 頁，"
          f"另加表格頁（`table`，頁上有測試集表格圖）{a.n_table} 頁，每頁來自不同課程；重新產生時沿用 csv 裡已有的頁與已填的內容："
          "雙欄（`two_column`，看閱讀順序）、低信心度（`low_conf`：平均信心度 < "
          f"{a.low_page_conf}，或 ≥{a.low_line_share:.0%} 的行低於 {min_conf}）、連字（`ligature`：text_norm 有修復連字）。"
          "每頁也列出其他標籤（`split` 有一般斷字修復，如 `wi th` → `with`；`cjk` 有中文；`orient` 統計圖／時間軸頁"
          "以文字方向分類重跑並逐行取信心度較高者；`noisy` 低信心度行 ≥30% 的頁；圖類型 = 這頁上的測試集圖）。", "",
          f"請在 `s04_4_review.csv` 填寫：主要文字是否正確讀出、閱讀順序、連字修復是否正確、中英混排／小字／表格的問題、常見錯誤。"
          f"下方 text_norm 依閱讀順序排列；⚠ 標記信心度低於 {mark_conf} 的行（建索引時排除）；表格頁另附依列與欄重建的格子。", "",
          "## 已知限制（不再修正，抽查時不必重複記錄）", "",
          *[f"- {x}" for x in KNOWN_LIMITS], "",
          "## 抽查頁", "",
          "| # | 頁 | 抽樣層 | 其他標籤 | 測試集圖 | 行數 | 平均信心度 | 低信心度行 | 連字修復 | 一般斷字修復 |",
          "|---:|---|---|---|---|---:|---:|---:|---:|---:|"]
    rows = []
    for i, (pid, s) in enumerate(chosen, 1):
        v, p = P[pid], P[pid]["page"]
        other = [t for t in v["tags"] if t != s]
        md.append(f"| {i} | [{pid}](#p{i}) | {s} | {', '.join(other)} | {', '.join(figs.get(pid, [])) or '（前後頁）'} | "
                  f"{len(p['lines'])} | {p['mean_conf']} | {v['low']} | {p['post']['repairs_ligature']} | {p['post']['repairs_split']} |")
        rows.append(dict(no=i, page_id=pid, stratum=s, tags=";".join(v["tags"]), figure_types=";".join(figs.get(pid, [])),
                         main_text_ok="", reading_order_ok="", ligature_ok="" if p["post"]["repairs_ligature"] else "n/a",
                         split_ok="" if p["post"]["repairs_split"] else "n/a",
                         mixed_zh_en="", small_text="", table="", errors="", notes=""))
        for k, v in (kept_rows.get(pid) or {}).items():  # keep what the reviewer already filled in
            if k in rows[-1] and k not in ("no", "page_id", "stratum", "tags", "figure_types") and v not in ("", "n/a"):
                rows[-1][k] = v
    for i, (pid, s) in enumerate(chosen, 1):
        p = P[pid]["page"]
        img = os.path.relpath(resolve(p["slide_path"]), out_dir).replace(os.sep, "/")
        md += ["", f"<a id=\"p{i}\"></a>", f"## {i}. {pid}（{s}）", "",
               f"標籤：{', '.join(P[pid]['tags'])}；片段 {p['chunk_id']}；{p['width']}×{p['height']}；欄數判定 two_column={p['two_column']}", "",
               f"<img src=\"{img}\" width=\"640\">", ""]
        for kind, name in (("ligature", "連字修復"), ("split", "一般斷字修復")):
            reps = [f"`{x}` → `{y}`" for l in p["lines"] for x, y, k in l.get("repairs", []) if k == kind]
            if reps:
                md += [f"{name}：" + "、".join(reps), ""]
        md += ["<details open><summary>text_norm（閱讀順序）</summary>", "", "```text"]
        md += [("⚠ " if p["lines"][j]["conf"] < mark_conf else "  ") + f"{p['lines'][j]['conf']:.2f}  {p['lines'][j]['text_norm']}"
               + (f"   〔另一次辨識：{p['lines'][j]['alt']['text']} {p['lines'][j]['alt']['conf']:.2f}〕" if "alt" in p["lines"][j] else "")
               for j in p["order"]]
        md += ["```", "</details>", ""]
        for tid, g in grids.get(pid, []):
            md += [f"表格格子重建（{tid}，{g['n_rows']} 列 × {g['n_cols']} 欄，信心度 ≥ {mark_conf} 的行）：", "",
                   "| " + " | ".join(f"c{k}" for k in range(g["n_cols"])) + " |", "|" + "---|" * g["n_cols"]]
            md += ["| " + " | ".join(c.replace("|", "/") for c in row) + " |" for row in g["cells"]]
            if g["spans"]:
                md += ["", "跨欄：" + "、".join(f"第 {x['row']} 列 `{x['text']}` 跨 c{x['cols'][0]}–c{x['cols'][-1]}" for x in g["spans"])]
            md += [""]
        md += [ "<details><summary>原始 OCR text（未重排、未修復）</summary>", "", "```text",
               p["text"], "```", "</details>"]
    open(os.path.join(out_dir, "s04_4_review.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")
    with open(os.path.join(out_dir, "s04_4_review.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    c = collections.Counter(t for pid, _ in chosen for t in P[pid]["tags"])
    print(f"{len(chosen)} pages; tags {dict(c)}; strata available "
          f"{ {s: sum(1 for v in P.values() if s in v['tags']) for s in ('two_column', 'low_conf', 'ligature', 'split', 'cjk', 'table', 'orient', 'noisy')} }")


if __name__ == "__main__":
    main()
