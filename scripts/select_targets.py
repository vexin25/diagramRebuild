"""Lock the analysis to the target figure types (user decision 2026-11-30).

Input : index/figures_<slug>_dedup.csv (+ _regions.csv for bbox/description), index/review_cs.csv (spot-check labels)
Output: index/target_figures_<tag>.csv  -- representatives only (is_representative=1) of the target types
  .venv/bin/python scripts/select_targets.py                       # CS  -> target_figures_cs.csv
  .venv/bin/python scripts/select_targets.py --domain business     # Business & Management -> target_figures_business.csv
"""
import argparse, collections, csv, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IDX = os.path.join(ROOT, "index")
DOMAINS = {"cs": "computer_science_information_technology", "business": "business_management"}
_ap = argparse.ArgumentParser(); _ap.add_argument("--domain", choices=list(DOMAINS), default="cs")
TAG = _ap.parse_args().domain
SLUG = DOMAINS[TAG]
TARGET = {  # VLM category -> target label
    "tree_hierarchy": "hierarchy", "architecture_diagram": "architecture", "flowchart": "flowchart",
    "cycle_diagram": "cycle", "matrix_diagram": "matrix",
    "bar_chart": "bar_chart", "pie_chart": "pie_chart", "line_chart": "line_chart",
}

regs = {r["crop_path"]: r for r in csv.DictReader(open(os.path.join(IDX, f"figures_{SLUG}_regions.csv"), encoding="utf-8-sig"))
        if r["status"] == "kept"}
dedup = list(csv.DictReader(open(os.path.join(IDX, f"figures_{SLUG}_dedup.csv"), encoding="utf-8-sig")))
all_n = collections.Counter(r["category"] for r in dedup if r["category"] in TARGET)
rows = [r for r in dedup if r["category"] in TARGET and r["is_representative"] == "1"]

cols = ["target_type", "category", "split", "course_id", "segment_id", "slide", "region", "group_size", "dup_kind",
        "bbox_x1", "bbox_y1", "bbox_x2", "bbox_y2", "description", "crop_path", "slide_path"]
with open(os.path.join(IDX, f"target_figures_{TAG}.csv"), "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f); w.writerow(cols)
    for r in sorted(rows, key=lambda r: (TARGET[r["category"]], r["slide"])):
        g = regs[r["crop_path"]]
        w.writerow([TARGET[r["category"]], r["category"], r["split"], r["course_id"], r["segment_id"], r["slide"],
                    r["region"], r["group_size"], r["dup_kind"], g["bbox_x1"], g["bbox_y1"], g["bbox_x2"], g["bbox_y2"],
                    g["description"], r["crop_path"], g["slide_path"]])

rev = collections.defaultdict(collections.Counter)
p = os.path.join(IDX, f"review_{TAG}.csv")  # manual spot-check (CS only)
if os.path.exists(p):
    for r in csv.DictReader(open(p, encoding="utf-8-sig")):
        if r["label"] and r["category"] in TARGET:
            rev[r["category"]][r["label"]] += 1
rep_n = collections.Counter(r["category"] for r in rows)
print(f"{'target':14s} {'crops':>7s} {'deduped':>8s} {'courses':>8s} {'is_fig':>7s} {'ok':>5s}  review errors")
tf = to = 0
for cat, lab in sorted(TARGET.items(), key=lambda kv: -rep_n[kv[0]]):
    c = rev[cat]; n = sum(c.values())
    fig = (c["ok"] + c["wrong_type"] + c["bad_crop"]) / n if n else 0; ok = c["ok"] / n if n else 0
    tf += fig * rep_n[cat]; to += ok * rep_n[cat]
    courses = len({r["course_id"] for r in rows if r["category"] == cat})
    print(f"{lab:14s} {all_n[cat]:7d} {rep_n[cat]:8d} {courses:8d} {fig:7.0%} {ok:5.0%}  "
          + ", ".join(f"{k}:{v}" for k, v in c.most_common() if k != "ok"))
N = sum(rep_n.values())
print(f"{'TOTAL':14s} {sum(all_n.values()):7d} {N:8d} {len({r['course_id'] for r in rows}):8d} {tf/N:7.1%} {to/N:5.1%}")
print("split:", dict(collections.Counter(r["split"] for r in rows)))
