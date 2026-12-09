"""S04.4 OCR spot check: sample pages and write a review sheet.

Strata (each page from a different course, fixed seed):
  two_column   ocr_post found side-by-side running text (reading order matters)
  low_conf     page mean conf < low_page_conf, or >= low_line_share of its lines below ocr_post.min_conf
  ligature     at least one ligature repair in text_norm (tag "split": other word-split repairs on the page)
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


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--config", default="configs/ocr.yaml")
    ap.add_argument("--n-per", type=int, default=10)
    ap.add_argument("--low-page-conf", type=float, default=0.75)
    ap.add_argument("--low-line-share", type=float, default=0.2)
    a = ap.parse_args()
    cfg = load_config(a.config)
    min_conf = cfg["ocr_post"]["min_conf"]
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
        P[pid] = dict(page=p, tags=tags, low=low)
    rng = random.Random(int(cfg["seed"]))
    chosen, used_courses = [], set()
    for stratum in ("two_column", "low_conf", "ligature"):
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
            if k == a.n_per:
                break
    md = ["# S04.4 OCR 人工抽查（30 頁）", "",
          f"由 `python -m eval.ocr_review_sample` 產生（seed {cfg['seed']}）。三個抽樣層各 {a.n_per} 頁，每頁來自不同課程："
          "雙欄（`two_column`，看閱讀順序）、低信心度（`low_conf`：平均信心度 < "
          f"{a.low_page_conf}，或 ≥{a.low_line_share:.0%} 的行低於 {min_conf}）、連字（`ligature`：text_norm 有修復連字）。"
          "每頁也列出其他標籤（`split` 有一般斷字修復，如 `wi th` → `with`；`cjk` 有中文；圖類型 = 這頁上的測試集圖）。", "",
          f"請在 `s04_4_review.csv` 填寫：主要文字是否正確讀出、閱讀順序、連字修復是否正確、中英混排／小字／表格的問題、常見錯誤。"
          f"下方 text_norm 依閱讀順序排列；⚠ 標記信心度低於 {min_conf} 的行（建索引時排除）。", "",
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
        md += [("⚠ " if p["lines"][j]["conf"] < min_conf else "  ") + f"{p['lines'][j]['conf']:.2f}  {p['lines'][j]['text_norm']}"
               for j in p["order"]]
        md += ["```", "</details>", "", "<details><summary>原始 OCR text（未重排、未修復）</summary>", "", "```text",
               p["text"], "```", "</details>"]
    open(os.path.join(out_dir, "s04_4_review.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")
    with open(os.path.join(out_dir, "s04_4_review.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    c = collections.Counter(t for pid, _ in chosen for t in P[pid]["tags"])
    print(f"{len(chosen)} pages; tags {dict(c)}; strata available "
          f"{ {s: sum(1 for v in P.values() if s in v['tags']) for s in ('two_column', 'low_conf', 'ligature', 'split', 'cjk')} }")


if __name__ == "__main__":
    main()
