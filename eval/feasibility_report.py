"""S01.5  Re-run the conversion flags on the annotated test sets and compare them with the old A/B/C verdicts.

  .venv/bin/python -m eval.feasibility_report                 # configs/feasibility_report.yaml
Outputs (out_dir):
  feasibility_v3.csv          one row per (figure, target): flag, feasible, lossy, needs, losses, need_attr, need_rel, reasons
  feasibility_v3_summary.md   flag shares per pair, main reasons
  feasibility_diff.csv        old verdict vs new flag for the pairs that exist in both versions
  feasibility_diff.md         transition counts per pair + the checks named in the plan (S01.5)
"""
from __future__ import annotations

import collections
import csv
import json
import os

from src.common.config import cli, resolve
from src.common.tracking import start_run
from src.convert.feasibility import judge, pairs_for

FLAGS = ["✗", "A", "B", "C", "B+C"]


def read_csv(p):
    return list(csv.DictReader(open(p, encoding="utf-8-sig")))


def write_csv(p, rows, cols):
    with open(p, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def load_figures(cfg):
    out = []
    for dom, path in cfg["report"]["annotations"].items():
        for line in open(resolve(path), encoding="utf-8"):
            r = json.loads(line)
            out.append((dom, r))
    return out


def run(cfg):
    rc = cfg["report"]
    tmap = cfg["report"]["type_map"]  # annotation type -> project type
    out_dir = resolve(rc["out_dir"])
    os.makedirs(out_dir, exist_ok=True)
    rows = []
    for dom, fig in load_figures(cfg):
        src = tmap.get(fig["type"], fig["type"])
        for tgt in pairs_for(src):
            r = judge(fig["typeir"], src, tgt)
            rows.append(dict(
                figure_id=fig["figure_id"], domain=dom, src=src, target=tgt, flag=r.flag, feasible=int(r.feasible),
                lossy=int(r.lossy), needs=int(r.needs), n_loss=len(r.loss_triples),
                losses=";".join(sorted({x["why"] for x in r.loss_triples})),
                need_attr=";".join(r.need_attr), need_rel=";".join(x["rel"] for x in r.need_rel),
                reasons=" | ".join(r.reasons)))
    cols = ["figure_id", "domain", "src", "target", "flag", "feasible", "lossy", "needs", "n_loss", "losses",
            "need_attr", "need_rel", "reasons"]
    write_csv(os.path.join(out_dir, "feasibility_v3.csv"), rows, cols)

    # summary
    md = ["# 轉換標記（v3：✗／有損 B／需推論 C）", "",
          "由 `python -m eval.feasibility_report` 產生；規則見 `configs/rules/feasibility.yaml`、`configs/phi_map.yaml`。",
          "IR 為 qwen3.8:27b 自動標註（未經人工確認）。", ""]
    metrics = {}
    for dom in ["cs", "business", "all"]:
        sub = [r for r in rows if dom == "all" or r["domain"] == dom]
        if not sub:
            continue
        md += [f"## {dom}（{len({r['figure_id'] for r in sub})} 張圖）", "",
               "| 來源 → 目標 | n | ✗ | A | B | C | B+C | 有 Need_rel | 有 Need_attr |", "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
        by = collections.defaultdict(list)
        for r in sub:
            by[(r["src"], r["target"])].append(r)
        for (s, t), rs in by.items():
            c = collections.Counter(r["flag"] for r in rs)
            n = len(rs)
            md.append(f"| {s} → {t} | {n} | " + " | ".join(f"{c[f] / n:.0%}" for f in FLAGS)
                      + f" | {sum(bool(r['need_rel']) for r in rs) / n:.0%} | {sum(bool(r['need_attr']) for r in rs) / n:.0%} |")
        md.append("")
        c = collections.Counter(r["flag"] for r in sub)
        for f in FLAGS:
            metrics[f"{dom}_share_{f}"] = round(c[f] / len(sub), 4)
    md += ["## 主要原因（all）", "", "| 來源 → 目標 | 原因（次數） |", "|---|---|"]
    by = collections.defaultdict(collections.Counter)
    for r in rows:
        for x in r["reasons"].split(" | "):
            if x:
                by[(r["src"], r["target"])][x.split(":")[0]] += 1
    for (s, t), c in by.items():
        md.append(f"| {s} → {t} | " + "<br>".join(f"{k} ({v})" for k, v in c.most_common(6)) + " |")
    open(os.path.join(out_dir, "feasibility_v3_summary.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")

    # diff vs old
    old = read_csv(resolve(rc["old_csv"]))
    old_t = rc["old_target_map"]
    new_by = {(r["figure_id"], r["src"], r["target"]): r for r in rows}
    diff, removed = [], collections.Counter()
    for o in old:
        src = tmap.get(o["src"], o["src"])
        tgt = old_t.get(o["target"])
        if tgt is None:
            removed[(src, o["target"])] += 1
            continue
        n = new_by.get((o["figure_id"], src, tgt))
        if n is None:
            removed[(src, o["target"])] += 1
            continue
        diff.append(dict(figure_id=o["figure_id"], domain=o["domain"], src=src, old_target=o["target"], target=tgt,
                         old_verdict=o["verdict"], new_flag=n["flag"], changed=int(o["verdict"] != n["flag"]),
                         old_losses=o["losses"], old_reasons=o["reasons"], old_gaps=o["gaps"],
                         new_losses=n["losses"], new_need_attr=n["need_attr"], new_need_rel=n["need_rel"],
                         new_reasons=n["reasons"]))
    write_csv(os.path.join(out_dir, "feasibility_diff.csv"), diff, list(diff[0]))
    dm = ["# 舊 A/B/C → 新標記差異（S01.5）", "",
          "舊版 C 是「棄權」，新版拆成 ✗（矛盾）與 C（需推論）；舊版的「缺口」現在計入 Need_attr，所以 A/B 會因缺口變成 C 或 B+C。", "",
          "| 來源 → 目標 | n | 改變 | 轉移（舊→新：次數） |", "|---|---:|---:|---|"]
    by = collections.defaultdict(list)
    for d in diff:
        by[(d["src"], d["old_target"], d["target"])].append(d)
    for (s, ot, t), ds in by.items():
        tr = collections.Counter(f"{d['old_verdict']}→{d['new_flag']}" for d in ds)
        dm.append(f"| {s} → {t}（舊 {ot}） | {len(ds)} | {sum(d['changed'] for d in ds) / len(ds):.0%} | "
                  + ", ".join(f"{k}: {v}" for k, v in tr.most_common()) + " |")
    dm += ["", "## 不再判定的舊組合（目標不在新類型清單，或 φ_T 未定義）", ""]
    dm += [f"- {s} → {t}: {n}" for (s, t), n in removed.items()]

    # plan checks
    a = [d for d in diff if d["src"] == "bar_chart" and d["target"] == "pie_chart"
         and "assume_parts_of_whole" in d["old_losses"]]
    a_c = sum(d["new_flag"] in ("C", "B+C") for d in a)
    l = [d for d in diff if d["src"] == "architecture" and d["target"] == "layered_stack" and d["new_flag"] != "✗"]
    l_c = sum("order" in d["new_need_rel"].split(";") for d in l)
    dm += ["", "## 規劃 S01.5 要確認的項目", "",
           f"- 長條 → 圓餅、舊版標為 B（`assume_parts_of_whole`）：{len(a)} 筆，新版為需推論（C 或 B+C）：{a_c} 筆。",
           f"- 架構 → 分層堆疊：{len(l)} 筆，圖層順序列入 Need_rel（order）：{l_c} 筆。"]
    open(os.path.join(out_dir, "feasibility_diff.md"), "w", encoding="utf-8").write("\n".join(dm) + "\n")
    metrics.update(bar_pie_parts_whole_old=len(a), bar_pie_parts_whole_now_needs=a_c,
                   layered_stack_total=len(l), layered_stack_order_need_rel=l_c,
                   diff_changed_share=round(sum(d["changed"] for d in diff) / len(diff), 4))
    return out_dir, metrics


def main():
    _, cfg = cli(__doc__, "configs/feasibility_report.yaml")
    with start_run("feasibility_report", cfg) as tr:
        out_dir, metrics = run(cfg)
        tr.log_metrics(metrics)
        for f in ("feasibility_v3_summary.md", "feasibility_diff.md"):
            tr.log_artifact(os.path.join(out_dir, f))
    print(json.dumps(metrics, ensure_ascii=False, indent=1))
    print("->", out_dir)


if __name__ == "__main__":
    main()
