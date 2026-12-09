"""lambda_3 OCR coverage of the test-set TypeIR drafts, per type, with the lowest timelines and Venn diagrams.

lambda_3 = lambda3(): structure figures only (7 structure types + table), every OCR line counted (no tick rule).
Charts (bar/line/pie): coverage with axis ticks left out, as a diagnostic only.
For timelines and Venn diagrams the 10 lowest figures are listed with the OCR text the IR does not have, to tell
an IR omission from OCR noise. Writes index/ocr/lambda3_report.md.

  .venv/bin/python -m eval.ocr_coverage_report [--config configs/ocr.yaml] [--worst 10]
"""
from __future__ import annotations

import argparse
import collections
import csv
import json
import os
import random
import statistics as stats

from src.common.config import load_config, resolve
from src.common.ocr_text import ir_elements, ir_texts
from src.common.textmatch import match_text
from src.common.tracking import start_run
from src.verify.ocr_coverage import CHART_TYPES, STRUCTURE_TYPES, coverage, tokens

WORST_TYPES = ("timeline", "venn")


def source_of(rule: str, line: str, ir: dict) -> str:
    """the IR text a composite / fragment line was matched to (for the audit samples)"""
    if rule == "composite":
        for f in ir_elements(ir):
            for i in range(len(f)):
                for j in range(i + 2, len(f) + 1):
                    if match_text(line, " ".join(f[i:j]), "label"):
                        return " + ".join(f[i:j])
    else:
        lt = tokens(line)
        for t in ir_texts(ir):
            tt = tokens(t)
            if any(tt[k:k + len(lt)] == lt for k in range(len(tt) - len(lt) + 1)):
                return t.replace("\n", " ")
    return "?"


def med(v):
    return f"{stats.median(v):.2f}" if v else "—"


def mean(v):
    return f"{stats.mean(v):.2f}" if v else "—"


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--config", default="configs/ocr.yaml")
    ap.add_argument("--prelabel", default="index/testset_v2/testset_prelabel.jsonl")
    ap.add_argument("--worst", type=int, default=10)
    ap.add_argument("--judgments", default="annotations/lambda3_judgments.csv")
    ap.add_argument("--samples", type=int, default=15, help="lines shown per rule for checking looseness")
    a = ap.parse_args()
    cfg = load_config(a.config)
    min_conf = cfg["ocr_post"]["conf_tiers"]["index"]
    out_dir = resolve(cfg["ocr"]["list_dir"])
    fo = {json.loads(l)["test_id"]: json.loads(l) for l in open(resolve(cfg["ocr_post"]["figure_ocr"]), encoding="utf-8")}
    crops = {r["test_id"]: r["crop_path"] for r in csv.DictReader(open(resolve(cfg["ocr"]["lists"]["testset"]["manifest"]),
                                                                     encoding="utf-8-sig")) if r["status"] == "selected"}
    jpath = resolve(a.judgments)
    judged = {r["test_id"]: r for r in csv.DictReader(open(jpath, encoding="utf-8-sig"))} if os.path.exists(jpath) else {}
    R = collections.defaultdict(lambda: collections.defaultdict(list))
    per_fig = collections.defaultdict(list)
    rule_n = collections.defaultdict(collections.Counter)
    rule_ex = collections.defaultdict(list)
    groups_n = collections.Counter()
    for l in open(resolve(a.prelabel), encoding="utf-8"):
        r = json.loads(l)
        t, f = r["type"], fo[r["test_id"]]
        chart = t in CHART_TYPES
        c = coverage(r["typeir"], f, min_conf, exclude_ticks=chart)
        R[t]["figures"].append(1)
        if c["coverage"] is None:
            continue
        R[t]["cov"].append(c["coverage"])
        R[t]["lines"].append(c["n_lines"])
        R[t]["match_only"].append(len(c["by_rule"]["match"]) / c["n_lines"])
        rule_n[t].update(counted=c["n_lines"], short=len(c["short"]), uncovered=len(c["uncovered"]),
                         **{k: len(v) for k, v in c["by_rule"].items()})
        rule_ex["composite"] += [(r["test_id"], x, source_of("composite", x, r["typeir"])) for x in c["by_rule"]["composite"]]
        if t in STRUCTURE_TYPES:
            rule_ex["fragment"] += [(r["test_id"], " / ".join(g["lines"]), g["ir_text"].replace("\n", " "))
                                    for g in c["fragment_groups"]]
            groups_n.update(len(g["lines"]) for g in c["fragment_groups"])
        if chart:
            R[t]["no_tick_rule"].append(coverage(r["typeir"], f, min_conf, exclude_ticks=False)["coverage"])
            R[t]["ticks"].append(len(c["ticks"]))
        if t in WORST_TYPES:
            per_fig[t].append((c["coverage"], r["test_id"], c, ir_texts(r["typeir"])))
    md = ["# λ₃ OCR 覆蓋率（測試集 TypeIR 草稿）", "",
          "由 `python -m eval.ocr_coverage_report` 產生。IR 是預標註草稿（不是標準答案）。OCR 行取 figure_ocr 中信心度 ≥ "
          f"{min_conf} 的行，去掉 3 字元以內數字字母混雜的片段。覆蓋率 = 有對應 IR 文字的 OCR 行 ÷ 計入的 OCR 行；"
          "比對用 `match_text`（標籤容許編輯距離 1，數字與日期須完全相符）。", "",
          "IR 文字（`ir_texts`）收集內容欄位裡所有印在圖上的字串與數字：label、title、condition、center_label、time、"
          "value／values、unit、座標軸的 label／low／high、cells 的 text、items、rows、columns、series 的 name、折線的 x／y、"
          "文氏圖的集合名稱。不收：id 與 id 參照、schema_version、type、style，以及解析器選的列舉值"
          "（shape、kind、layout、value_source、scale、directed、矩陣格子的 row／col）。", "",
          "**比對規則**（`src/verify/ocr_coverage.py`）：2 個字元以下、不含數字的 OCR 片段不列入分母（規則 3）。"
          "計入的行依序檢查：`match`＝與某段 IR 文字 match_text 相符；`composite`＝同一個 IR 元素的多個欄位依序相連拼成"
          "（例如 label＋time，不同元素的文字不合併，規則 1）；`fragment`＝拼回完整標籤：幾個 OCR 片段各是同一段 IR 文字中以完整字詞為邊界的一部分"
          "（忽略空格，數字須完全相同），在位置上相鄰（同一標籤範圍內上下排列：水平重疊、上下間距 ≤ 1 個行高），"
          "合起來涵蓋該 IR 文字至少 80% 的字元且至少兩個字，才一起算已涵蓋；只對上單一個字的不算（規則 2）。", "",
          "## 結構圖：λ₃（不排除任何行）", "",
          "| 類型 | 圖數 | 有可用文字 | λ₃ 中位數 | λ₃ 平均 | 只用 match 的中位數 | 每圖 OCR 行數中位數 |",
          "|---|---:|---:|---:|---:|---:|---:|"]
    allv = []
    for t in STRUCTURE_TYPES:
        v = R[t]
        allv += v["cov"]
        md.append(f"| {t} | {len(v['figures'])} | {len(v['cov'])} | {med(v['cov'])} | {mean(v['cov'])} | "
                  f"{med(v['match_only'])} | {med(v['lines'])} |")
    md += [f"| **結構圖合計** | {sum(len(R[t]['figures']) for t in STRUCTURE_TYPES)} | {len(allv)} | **{med(allv)}** | "
           f"{mean(allv)} | {med([x for t in STRUCTURE_TYPES for x in R[t]['match_only']])} | |", "",
           "## 各規則涵蓋的行數", "",
           "百分比的分母是計入的行數（已去掉規則 3 排除的短片段；統計圖另去掉刻度）。",
           "如果某條規則占比異常高，或下方抽樣有明顯不該算涵蓋的例子，代表那條規則太寬鬆。", "",
           "| 類型 | 計入的行 | match | composite（規則 1） | fragment（規則 2） | 未涵蓋 | 規則 3 排除的短片段 |",
           "|---|---:|---:|---:|---:|---:|---:|"]
    tot = collections.Counter()
    for t in STRUCTURE_TYPES + CHART_TYPES:
        n = rule_n[t]
        if t in STRUCTURE_TYPES:
            tot.update(n)
        pc = lambda k, n=n: f"{n[k]} ({n[k] / n['counted']:.1%})" if n["counted"] else "0"
        md.append(f"| {t} | {n['counted']} | {pc('match')} | {pc('composite')} | {pc('fragment')} | {pc('uncovered')} | {n['short']} |")
    pt = lambda k: f"{tot[k]} ({tot[k] / tot['counted']:.1%})"
    md += [f"| **結構圖合計** | {tot['counted']} | {pt('match')} | {pt('composite')} | {pt('fragment')} | {pt('uncovered')} | {tot['short']} |", ""]
    ng = sum(groups_n.values())
    md += [f"規則 2 在結構圖拼回了 {ng} 個標籤，每個標籤由幾行組成："
           + "、".join(f"{k} 行 {v} 個" for k, v in sorted(groups_n.items())) + "。", ""]
    rng = random.Random(int(cfg["seed"]))
    for k, name in (("composite", "規則 1 composite"), ("fragment", "規則 2 fragment")):
        ex = list(rule_ex[k])
        rng.shuffle(ex)
        unit = "行" if k == "composite" else "個標籤"
        md += [f"{name} 的隨機抽樣（{min(a.samples, len(ex))} / {len(ex)} {unit}）：", ""]
        md += [f"- `{tid}`：OCR `{x.replace('|', '/')}` ← IR `{src.replace('|', '/')}`" for tid, x, src in ex[:a.samples]]
        md += [""]
    md += ["## 統計圖：覆蓋率（診斷用，不算 λ₃）", "",
           "| 類型 | 圖數 | 有可用文字 | 覆蓋率中位數（排除刻度） | 平均 | 不排除刻度的中位數 | 有刻度被排除的圖 | 排除的行 |",
           "|---|---:|---:|---:|---:|---:|---:|---:|"]
    for t in CHART_TYPES:
        v = R[t]
        md.append(f"| {t} | {len(v['figures'])} | {len(v['cov'])} | {med(v['cov'])} | {mean(v['cov'])} | {med(v['no_tick_rule'])} | "
                  f"{sum(1 for x in v['ticks'] if x)} | {sum(v['ticks'])} |")
    md += ["", "## 刻度規則（決定紀錄）", "",
           "- **規則**：座標軸刻度是只含數字（canon_number 可解析，例如 0、20%、$5k、1990）、沿同一軸排列（同一列，或左緣／中心／右緣在半個行高內對齊）、"
           "間距相等（每段間距與中位數相差 ≤ 20%）、連續至少 3 個的行。",
           "- **只用在統計圖**（bar_chart、line_chart、pie_chart），而且只用在診斷用的覆蓋率。",
           "- **結構圖不套用**：7 種結構圖和表格都在 `tick_exempt_types` 裡，λ₃ 不排除任何行。"
           "原因：試算時這條規則在結構圖上排除的多半是內容，例如時間軸的年份（18 張圖 148 行）、表格的數字欄（31 張圖 614 行）、"
           "流程圖的步驟編號。"]
    for t in WORST_TYPES:
        rows = sorted(per_fig[t], key=lambda x: (x[0], x[1]))[:a.worst]
        md += ["", f"## {t}：覆蓋率最低的 {len(rows)} 張", "",
               "「OCR 有、IR 沒有」是計入分母但三條規則都沒有涵蓋的 OCR 行。請判斷是 IR 漏記（草稿要在 S06 補上）"
               "還是 OCR 雜訊（行內容讀錯、裝飾文字、圖外的字被框進來）。判定記在 `annotations/lambda3_judgments.csv`，"
               "重新產生報告時會填進「判定」欄。", "",
               "| # | 圖 | 覆蓋率 | 已涵蓋／OCR 行 | OCR 有、IR 沒有 | IR 文字 | 判定 |", "|---:|---|---:|---:|---|---|---|"]
        for i, (cv, tid, c, texts) in enumerate(rows, 1):
            img = os.path.relpath(resolve(crops[tid]), out_dir).replace(os.sep, "/")
            unc = "<br>".join(f"`{x.replace('|', '/')}`" for x in c["uncovered"])
            irt = "、".join(x.replace("|", "/").replace("\n", " ") for x in texts) or "（空）"
            jd = judged.get(tid)
            md.append(f"| {i} | [{tid}]({img}) | {cv:.2f} | {c['covered']}/{c['n_lines']} | {unc} | {irt} | "
                      f"{(jd['judgment'] + ('：' + jd['note'] if jd.get('note') else '')) if jd else ''} |")
        md += ["", "<details><summary>縮圖</summary>", ""]
        md += [f"**{tid}**（{cv:.2f}）<br><img src=\"{os.path.relpath(resolve(crops[tid]), out_dir).replace(os.sep, '/')}\" "
               f"width=\"420\"><br>" for cv, tid, _, _ in rows]
        md += ["", "</details>"]
    path = os.path.join(out_dir, "lambda3_report.md")
    open(path, "w", encoding="utf-8").write("\n".join(md) + "\n")
    with start_run("lambda3_report", cfg) as tr:
        tr.log_metrics({f"lambda3_median_{t}": stats.median(R[t]["cov"]) for t in STRUCTURE_TYPES if R[t]["cov"]}
                       | {"lambda3_median_structure": stats.median(allv)})
    print(path)


if __name__ == "__main__":
    main()
