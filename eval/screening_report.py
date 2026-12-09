"""Screening report for test set v2: rejection reasons per type, hierarchy figures that failed with
"more than one parent" (for a manual check whether they are really architecture diagrams), and the timeline pass rate.

Reads the prelabel screen log (latest record per crop_path) and the manifest; writes
index/testset_v2/screening_report.md. Hierarchy figures in the list whose crop file is missing are re-cropped
(same crop as data_pipeline.recrop_testset) so every image link opens.

  .venv/bin/python -m eval.screening_report [--config configs/prelabel.yaml]
"""
from __future__ import annotations

import argparse
import collections
import csv
import os
import re

from PIL import Image

from data_pipeline.recrop_testset import crop_box
from data_pipeline.sample_testset import excluded_by, load_population, load_screen_log
from src.common.config import load_config, resolve

DECISIONS = [("keep", "保留"), ("misclassified", "類型不符"), ("not_figure", "不是圖"), ("blurry", "模糊"),
             ("bad_crop", "裁切不良"), ("too_simple", "太簡單"), ("annotation_failed", "標註失敗")]
MULTI_PARENT = "more than one parent"
NODE_RE = re.compile(r"node '([^']+)' has more than one parent")


def pct(a: int, b: int) -> str:
    return f"{a / b:.1%}" if b else "—"


def fail_kind(r: dict) -> str:
    errs = " ".join(r.get("errors") or [])
    if MULTI_PARENT in errs:
        return "多個父節點"
    if "max_tokens" in errs:
        return "超過 max_tokens"
    if errs.startswith("screen:") or "Timeout" in errs or "Error" in errs.split(":")[0]:
        return "呼叫失敗"
    return "其他驗證錯誤"


def rel(path: str, out_dir: str) -> str:
    return os.path.relpath(resolve(path), out_dir).replace(os.sep, "/")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--config", default="configs/prelabel.yaml")
    a = ap.parse_args()
    cfg = load_config(a.config)
    tc = cfg["testset"]
    out = resolve(tc["out_dir"])
    log = load_screen_log(cfg)
    pop = {r["crop_path"]: r for r in load_population(cfg)}
    man = {r["crop_path"]: r for r in csv.DictReader(open(os.path.join(out, "testset_manifest.csv"), encoding="utf-8-sig"))
           if r["status"] == "selected"}
    types = list(tc["quota"])
    by_type = collections.defaultdict(list)
    for r in log.values():
        by_type[r["type"]].append(r)

    md = ["# 測試集 v2 篩選報告", "",
          f"由 `python -m eval.screening_report` 依 `{a.config}` 產生。資料來源：`{tc['prelabel_log']}`"
          "（每張圖取最新一筆紀錄），包含舊自動測試集匯入的篩選結果（`legacy_auto_testset`）與本次 Qwen 預標註（`prelabel`）。",
          "", "## 1. 各類型的淘汰原因", "",
          "百分比的分母是該類型已篩選的張數。「保留」是通過篩選且 TypeIR 通過 ir-1.0 驗證；"
          "架構圖另有「元件超過 30」的規則排除，保留後才套用，所以列在最後一欄。", "",
          "| 類型 | 已篩選 | " + " | ".join(n for _, n in DECISIONS) + " | 規則排除 | 入選 |",
          "|---|---:|" + "---:|" * (len(DECISIONS) + 2)]
    tot = collections.Counter()
    for t in types:
        rs = by_type[t]
        c = collections.Counter(r["decision"] for r in rs)
        rule = (tc.get("exclude") or {}).get(t)
        ex = sum(1 for r in rs if r["decision"] == "keep" and excluded_by(r.get("typeir") or {}, rule))
        sel = sum(1 for r in rs if r["crop_path"] in man)
        tot.update(c, screened=len(rs), excluded=ex, selected=sel)
        md.append(f"| {t} | {len(rs)} | " + " | ".join(f"{c[d]} ({pct(c[d], len(rs))})" for d, _ in DECISIONS)
                  + f" | {ex} | {sel} |")
    n = tot["screened"]
    md.append(f"| **合計** | **{n}** | " + " | ".join(f"**{tot[d]}** ({pct(tot[d], n)})" for d, _ in DECISIONS)
              + f" | **{tot['excluded']}** | **{tot['selected']}** |")

    # annotation failures split by cause
    md += ["", "標註失敗的原因：", "", "| 類型 | 多個父節點 | 超過 max_tokens | 其他驗證錯誤 | 呼叫失敗 |", "|---|---:|---:|---:|---:|"]
    kinds = ["多個父節點", "超過 max_tokens", "其他驗證錯誤", "呼叫失敗"]
    for t in types:
        k = collections.Counter(fail_kind(r) for r in by_type[t] if r["decision"] == "annotation_failed")
        if k:
            md.append(f"| {t} | " + " | ".join(str(k[x]) for x in kinds) + " |")

    # what the screen said misclassified figures really are
    md += ["", "類型不符的圖，VLM 判斷的實際類型（前 5 名）：", "", "| 類型 | 實際類型 |", "|---|---|"]
    for t in types:
        k = collections.Counter((r.get("screen") or {}).get("true_type", "?") if isinstance(r.get("screen"), dict) else "?"
                                for r in by_type[t] if r["decision"] == "misclassified")
        if k:
            md.append(f"| {t} | " + "、".join(f"{x} {v}" for x, v in k.most_common(5)) + " |")

    # hierarchy multi-parent
    hp = [r for r in by_type["hierarchy"]
          if any(MULTI_PARENT in e for e in (r.get("errors") or []) + (r.get("first_errors") or []))]
    failed = sorted((r for r in hp if r["decision"] == "annotation_failed"), key=lambda r: r["crop_path"])
    rescued = sorted((r for r in hp if r["decision"] != "annotation_failed"), key=lambda r: r["crop_path"])
    made = 0
    for r in hp:
        p = resolve(r["crop_path"])
        g = pop.get(r["crop_path"])
        if not os.path.exists(p) and g and g["slide_path"]:
            im = Image.open(resolve(g["slide_path"]))
            os.makedirs(os.path.dirname(p), exist_ok=True)
            im.convert("RGB").crop(crop_box(g, *im.size)).save(p)
            made += 1
    md += ["", "## 2. 階層圖「多個父節點」失敗清單", "",
           f"共 {len(failed)} 張：VLM 產生的階層 IR 有節點出現兩個以上的父節點，違反樹狀結構，重試一次後仍失敗"
           f"（其中 {sum(1 for r in failed if not any(MULTI_PARENT in e for e in r.get('errors') or []))} 張重試時改為其他錯誤，"
           "例如超過 max_tokens），因此沒有進入測試集。請人工確認是否其實是架構圖（多對多連線）或其他圖。"
           "「人工判定」欄留空，填 architecture / hierarchy / other。"
           + (f"其中 {made} 張原本沒有裁切圖，已補裁。" if made else ""), "",
           "| # | 圖片 | 投影片 | 課程 | 多父節點 | VLM 篩選說明 | 人工判定 |", "|---:|---|---|---|---|---|---|"]

    def row(i, r):
        g = pop.get(r["crop_path"], {})
        err = next((e for e in (r.get("errors") or []) + (r.get("first_errors") or []) if MULTI_PARENT in e), "")
        nodes = sorted(set(NODE_RE.findall(err)))
        reason = (r.get("screen") or {}).get("reason", "") if isinstance(r.get("screen"), dict) else ""
        return (f"| {i} | [{os.path.basename(r['crop_path'])}]({rel(r['crop_path'], out)}) | "
                f"[{g.get('slide', '')}]({rel(g['slide_path'], out)}) | {r['course_id']} | {', '.join(nodes)} | "
                f"{reason.replace('|', '/')} | |" if g.get("slide_path") else f"| {i} | {r['crop_path']} | | | | | |")

    md += [row(i, r) for i, r in enumerate(failed, 1)]
    md += ["", f"另有 {len(rescued)} 張第一次產生時有多個父節點，重試後通過驗證"
           "（重試可能硬把圖改成樹，建議一併確認）。標 ✓ 的已入選測試集：", "",
           "| # | 圖片 | 投影片 | 課程 | 第一次的多父節點 | 入選 | 人工判定 |", "|---:|---|---|---|---|---|---|"]
    for i, r in enumerate(rescued, 1):
        g = pop.get(r["crop_path"], {})
        err = next((e for e in r.get("first_errors") or [] if MULTI_PARENT in e), "")
        nodes = sorted(set(NODE_RE.findall(err)))
        tid = man.get(r["crop_path"], {}).get("test_id", "")
        md.append(f"| {i} | [{os.path.basename(r['crop_path'])}]({rel(r['crop_path'], out)}) | "
                  f"[{g.get('slide', '')}]({rel(g['slide_path'], out)}) | {r['course_id']} | {', '.join(nodes)} | "
                  f"{'✓ ' + tid if tid else ''} | |")
    md += ["", "<details><summary>縮圖（失敗清單）</summary>", ""]
    md += [f"**{i}. {os.path.basename(r['crop_path'])}**<br><img src=\"{rel(r['crop_path'], out)}\" width=\"420\"><br>"
           for i, r in enumerate(failed, 1)]
    md += ["", "</details>"]

    # timeline
    rs = by_type["timeline"]
    c = collections.Counter(r["decision"] for r in rs)
    rule_simple = sum(1 for r in rs if r["decision"] == "too_simple" and r.get("too_simple_rule"))
    screen_rej = sum(c[d] for d in ("misclassified", "not_figure", "blurry", "bad_crop")) + c["too_simple"] - rule_simple
    pool = sum(1 for r in pop.values() if r["type"] == "timeline")
    sel = [m for m in man.values() if m["type"] == "timeline"]
    allc = collections.Counter(r["decision"] for r in log.values())
    md += ["", "## 3. 時間軸的最終通過率", "",
           f"**通過率 {pct(c['keep'], len(rs))}**（保留 {c['keep']} / 已篩選 {len(rs)}），"
           f"全部類型平均 {pct(allc['keep'], len(log))}。", "",
           "| 階段 | 張數 | 佔已篩選 |", "|---|---:|---:|",
           f"| 母體（去重） | {pool} | |",
           f"| 已篩選 | {len(rs)} | 100% |",
           f"| 篩選階段淘汰（類型不符、不是圖、模糊、裁切不良、VLM 判為太簡單） | {screen_rej} | {pct(screen_rej, len(rs))} |",
           f"| 標註失敗 | {c['annotation_failed']} | {pct(c['annotation_failed'], len(rs))} |",
           f"| 結構規則判為太簡單（{', '.join(sorted({str(r['too_simple_rule']) for r in rs if r.get('too_simple_rule')})) or '—'}） "
           f"| {rule_simple} | {pct(rule_simple, len(rs))} |",
           f"| **保留（TypeIR 通過驗證）** | **{c['keep']}** | **{pct(c['keep'], len(rs))}** |",
           f"| 入選測試集（分層、每課上限後） | {len(sel)} | |", "",
           "入選的時間軸依層分布：" + "、".join(f"{k} {v}" for k, v in
                                       sorted(collections.Counter(m["stratum_actual"] for m in sel).items())) + "。"]
    path = os.path.join(out, "screening_report.md")
    open(path, "w", encoding="utf-8").write("\n".join(md) + "\n")
    print(f"wrote {path}: {len(failed)} multi-parent failures, {len(rescued)} rescued, {made} crops made")


if __name__ == "__main__":
    main()
