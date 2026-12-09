"""lambda_3 OCR coverage of the test-set TypeIR drafts, per type.

lambda_3 = coverage with axis tick labels left out of the denominator, for structure figures only; charts
(bar/line/pie) are listed as a diagnostic. Also shows the coverage before the tick rule, and which lines the
rule removed, so its effect on timelines and tables (numeric, evenly spaced labels that are content) can be checked.
Writes index/ocr/lambda3_report.md.

  .venv/bin/python -m eval.ocr_coverage_report [--config configs/ocr.yaml]
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import statistics as stats

from src.common.config import load_config, resolve
from src.common.tracking import start_run
from src.verify.ocr_coverage import CHART_TYPES, STRUCTURE_TYPES, coverage


def med(v):
    return f"{stats.median(v):.2f}" if v else "—"


def mean(v):
    return f"{stats.mean(v):.2f}" if v else "—"


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--config", default="configs/ocr.yaml")
    ap.add_argument("--prelabel", default="index/testset_v2/testset_prelabel.jsonl")
    a = ap.parse_args()
    cfg = load_config(a.config)
    min_conf = cfg["ocr_post"]["conf_tiers"]["index"]
    fo = {json.loads(l)["test_id"]: json.loads(l) for l in open(resolve(cfg["ocr_post"]["figure_ocr"]), encoding="utf-8")}
    R = collections.defaultdict(lambda: collections.defaultdict(list))
    examples = collections.defaultdict(list)
    for l in open(resolve(a.prelabel), encoding="utf-8"):
        r = json.loads(l)
        f = fo[r["test_id"]]
        new, old = coverage(r["typeir"], f, min_conf), coverage(r["typeir"], f, min_conf, exclude_ticks=False)
        t = r["type"]
        R[t]["figures"].append(1)
        if new["coverage"] is not None:
            R[t]["new"].append(new["coverage"])
        if old["coverage"] is not None:
            R[t]["old"].append(old["coverage"])
        R[t]["ticks"].append(len(new["ticks"]))
        if new["ticks"] and len(examples[t]) < 3:
            examples[t].append((r["test_id"], new["ticks"][:8]))
    out = os.path.join(resolve(cfg["ocr"]["list_dir"]), "lambda3_report.md")
    md = ["# λ₃ OCR 覆蓋率（測試集 TypeIR 草稿）", "",
          "由 `python -m eval.ocr_coverage_report` 產生。IR 是預標註草稿（不是標準答案），OCR 行取信心度 ≥ "
          f"{min_conf}、去掉 3 字元以內數字字母混雜的片段。",
          "**座標軸刻度不算分母**：只含數字、沿同一軸排列（同一列，或左緣／中心／右緣對齊）且間距相等（每段間距與中位數相差 ≤ 20%）、"
          "連續至少 3 個的行。", "",
          "## 結構圖：λ₃", "",
          "| 類型 | 圖數 | 有可用文字 | λ₃ 中位數 | λ₃ 平均 | 排除刻度前中位數 | 有刻度被排除的圖 | 排除的行 |",
          "|---|---:|---:|---:|---:|---:|---:|---:|"]
    allv = []

    def row(t):
        v = R[t]
        return (f"| {t} | {len(v['figures'])} | {len(v['new'])} | {med(v['new'])} | {mean(v['new'])} | {med(v['old'])} | "
                f"{sum(1 for x in v['ticks'] if x)} | {sum(v['ticks'])} |")

    for t in STRUCTURE_TYPES:
        md.append(row(t))
        allv += R[t]["new"]
    md += [f"| **結構圖合計** | {sum(len(R[t]['figures']) for t in STRUCTURE_TYPES)} | {len(allv)} | **{med(allv)}** | "
           f"{mean(allv)} | {med([x for t in STRUCTURE_TYPES for x in R[t]['old']])} | | |", "",
           "## 統計圖：覆蓋率（診斷用，不算 λ₃）", "",
           "| 類型 | 圖數 | 有可用文字 | 覆蓋率中位數 | 平均 | 排除刻度前中位數 | 有刻度被排除的圖 | 排除的行 |",
           "|---|---:|---:|---:|---:|---:|---:|---:|"]
    md += [row(t) for t in CHART_TYPES]
    md += ["", "## 被當成刻度排除的例子", "",
           "時間軸的年份與表格的數字欄若等距排列，也會被排除；它們是內容而不是刻度，請留意下列例子。", ""]
    for t in STRUCTURE_TYPES + CHART_TYPES:
        for tid, ticks in examples.get(t, []):
            md.append(f"- {t} `{tid}`：" + "、".join(f"`{x}`" for x in ticks))
    open(out, "w", encoding="utf-8").write("\n".join(md) + "\n")
    with start_run("lambda3_report", cfg) as tr:
        tr.log_metrics({f"lambda3_median_{t}": stats.median(R[t]["new"]) for t in STRUCTURE_TYPES if R[t]["new"]}
                       | {"lambda3_median_structure": stats.median(allv)})
    print("\n".join(md[6:6 + len(STRUCTURE_TYPES) + 7 + len(CHART_TYPES)]))
    print(out)


if __name__ == "__main__":
    main()
