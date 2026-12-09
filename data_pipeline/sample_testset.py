"""S02.1–S02.2  Stratified 1,000-figure test set (Business & Management) under configs/testset.yaml.

  .venv/bin/python -m data_pipeline.sample_testset                  # allocate -> out_dir
  .venv/bin/python -m data_pipeline.sample_testset --check-counts   # S02.1: per-type counts vs category_map.yaml

Procedure (for the dataset section):
  population : de-duplicated representatives of index/figures_<domain>_dedup.csv whose VLM category maps to a
               project type (configs/category_map.yaml)
  order      : per type, crop paths sorted then shuffled with Random(f"{seed}-{type}")
  screening  : decisions and TypeIR drafts come from the prelabel log (data_pipeline/prelabel.py; earlier
               auto_testset results are imported into it). Rejected figures stay out. Kept ones have a TypeIR,
               so their size (size_measure) is known.
  exclusion  : `exclude` rules on the TypeIR (architecture: more than 30 components); excluded figures are
               counted but never selected
  strata     : strata_mode "tertile": cut points = the 1/3 and 2/3 quantiles (nearest rank) of the sizes of the
               type's kept figures; small <= q1 < medium <= q2 < large. strata_mode "fixed": the `max` values.
               Target shares 4:4:2 of the quota (largest remainder rounding).
  selection  : per type, per stratum, kept figures in order; at most per_course_max figures per course over the
               whole test set (types with the scarcest pool pick first)
  shortfall  : unscreened candidates go to screening_queue.csv. Queue length per type =
               max over short strata of ceil(short_s / (p_s x keep_rate) x oversample), p_s = stratum share
               among kept figures of the type (1/3 for tertiles, plan share for fixed, if none known),
               keep_rate = kept / screened (0.6 if none); capped at queue_cap_factor x short / keep_rate.
               Queued candidates count against the course cap.
  backfill   : only when necessary: a type with no unscreened candidates left (or allow_backfill: true), or a
               stratum that cannot exist (tertile cut points coincide, e.g. matrices: most are 2x2, q1 = q2 = 4),
               fills a short stratum from the closest other stratum. The manifest keeps both stratum_slot (the quota
               slot filled) and stratum_actual (the figure's own stratum).
  gold IR    : gold_ir_ratio of each type's quota, spread over strata by the same rounding, chosen in order
Re-run after screening the queue: selection fills up and the queue shrinks. A type is `complete` when all its
strata are full. Every TypeIR here is a prelabel draft (provenance.status = prelabel_draft), corrected in S06.

Outputs (out_dir): testset_manifest.csv, screening_queue.csv, testset_courses.csv, courses.txt, testset_prelabel.jsonl
(selected figures with their draft TypeIR), allocation.md
"""
from __future__ import annotations

import argparse
import collections
import csv
import hashlib
import json
import math
import os
import random

from src.common.config import load_config, load_yaml, resolve, set_seed
from src.common.tracking import start_run
from src.ir.triples import line_x_values


def read_csv(p):
    return list(csv.DictReader(open(p, encoding="utf-8-sig")))


def write_csv(p, rows, cols):
    with open(p, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def read_jsonl(p):
    """tolerates a truncated last line (a run killed mid-write)"""
    out = []
    if not os.path.exists(p):
        return out
    for line in open(p, encoding="utf-8"):
        line = line.strip()
        if line:
            try:
                out.append(json.loads(line))
            except json.JSONDecodeError:
                pass
    return out


def largest_remainder(total: int, shares: list[float]) -> list[int]:
    raw = [total * s / sum(shares) for s in shares]
    out = [math.floor(x) for x in raw]
    for i in sorted(range(len(raw)), key=lambda i: (-(raw[i] - out[i]), i))[: total - sum(out)]:
        out[i] += 1
    return out


def ir_size(ir: dict, measure: str) -> int:
    n = 0
    for p in measure.split("+"):
        if p == "bars":
            n += len(ir.get("categories", [])) * max(1, len(ir.get("series", [])))
        elif p == "points":
            n += len(line_x_values(ir))
        elif p == "items":
            n += sum(len(r.get("items", [])) for r in ir.get("regions", []))
        else:
            n += len(ir.get(p, []))
    return n


def tertile_cuts(sizes: list[int]) -> list[int] | None:
    """nearest-rank 1/3 and 2/3 quantiles; None with fewer than 3 sizes"""
    if len(sizes) < 3:
        return None
    s = sorted(sizes)
    return [s[math.ceil(len(s) / 3) - 1], s[math.ceil(2 * len(s) / 3) - 1]]


def stratum_of(size: int, strata: list[dict], cuts: list[int] | None = None) -> str:
    bounds = cuts if cuts is not None else [s["max"] for s in strata[:-1]]
    for s, b in zip(strata, bounds):
        if size <= b:
            return s["name"]
    return strata[-1]["name"]


def excluded_by(ir: dict, rule: dict | None) -> str:
    if not rule:
        return ""
    n = len(ir.get("components", []))
    if "max_components" in rule and n > rule["max_components"]:
        return f"components {n} > {rule['max_components']}"
    return ""


def load_population(cfg):
    tc = cfg["testset"]
    cmap = load_yaml(resolve(tc["category_map"]))["map"]
    dom = tc["domain"]
    idx = resolve(cfg["paths"]["index"])
    regs = {r["crop_path"]: r for r in read_csv(os.path.join(idx, f"figures_{dom}_regions.csv")) if r["status"] == "kept"}
    pop = []
    for r in read_csv(os.path.join(idx, f"figures_{dom}_dedup.csv")):
        if r["is_representative"] != "1" or r["category"] not in cmap:
            continue
        g = regs.get(r["crop_path"], {})
        pop.append(dict(type=cmap[r["category"]], vlm_category=r["category"], split=r["split"], course_id=r["course_id"],
                        segment_id=r["segment_id"], slide=r["slide"], region=r["region"], crop_path=r["crop_path"],
                        slide_path=g.get("slide_path", ""), bbox_x1=g.get("bbox_x1", ""), bbox_y1=g.get("bbox_y1", ""),
                        bbox_x2=g.get("bbox_x2", ""), bbox_y2=g.get("bbox_y2", ""), description=g.get("description", "")))
    return pop


def load_screen_log(cfg) -> dict:
    """crop_path -> latest prelabel record"""
    return {r["crop_path"]: r for r in read_jsonl(resolve(cfg["testset"]["prelabel_log"]))}


def check_counts(cfg):
    pop = load_population(cfg)
    exp = load_yaml(resolve(cfg["testset"]["category_map"]))["expected_counts"][cfg["testset"]["domain"]]
    got = collections.Counter(r["type"] for r in pop)
    ok = True
    for t in sorted(set(exp) | set(got)):
        flag = "" if exp.get(t) == got.get(t) or t not in exp else "  <-- mismatch"
        ok &= not flag
        print(f"{t:13s} expected {exp.get(t, '-'):>6} got {got.get(t, 0):6d}{flag}")
    return ok


def allocate(cfg, log: dict | None = None):
    tc = cfg["testset"]
    seed = int(cfg["seed"])
    quota, strata = tc["quota"], tc["strata"]
    names = [s["name"] for s in strata]
    mode = tc.get("strata_mode", "fixed")
    pop = load_population(cfg)
    log = load_screen_log(cfg) if log is None else log

    per_type = collections.defaultdict(list)
    for r in pop:
        per_type[r["type"]].append(r)
    cuts_by_type = {}
    for t, rows in per_type.items():
        rows.sort(key=lambda r: r["crop_path"])
        random.Random(f"{seed}-{t}").shuffle(rows)
        for i, r in enumerate(rows):
            rec = log.get(r["crop_path"])
            r.update(order=i, screen=(rec or {}).get("decision", ""), size="", stratum_actual="", excluded="",
                     ir_status="", schema_version="")
            if rec and rec["decision"] == "keep" and rec.get("typeir") and rec.get("type") == t:
                r["size"] = ir_size(rec["typeir"], tc["size_measure"][t])
                r["excluded"] = excluded_by(rec["typeir"], (tc.get("exclude") or {}).get(t))
                r["ir_status"] = rec.get("provenance", {}).get("status", "")
                r["schema_version"] = rec["typeir"].get("schema_version", "")
        sizes = [r["size"] for r in rows if r["size"] != "" and not r["excluded"]]
        cuts = tertile_cuts(sizes) if mode == "tertile" else None
        cuts_by_type[t] = cuts
        for r in rows:
            if r["size"] != "" and not r["excluded"] and (mode != "tertile" or cuts):
                r["stratum_actual"] = stratum_of(r["size"], strata, cuts)

    missing = set(quota) - set(per_type)
    if missing:
        raise SystemExit(f"no population for types {sorted(missing)}")
    type_order = sorted(quota, key=lambda t: -quota[t] / len(per_type[t]))  # scarcest type picks courses first
    course_n = collections.Counter()
    cap = int(tc["per_course_max"])
    selected, queue, report = [], [], {}

    for t in type_order:
        rows = per_type[t]
        target = dict(zip(names, largest_remainder(quota[t], [s["share"] for s in strata])))
        known = [r for r in rows if r["stratum_actual"]]
        screened = [r for r in rows if r["screen"]]
        n_excluded = sum(bool(r["excluded"]) for r in rows)
        unscreened = [r for r in rows if not r["screen"]]
        got = {n: [] for n in names}
        for r in known:
            if len(got[r["stratum_actual"]]) < target[r["stratum_actual"]] and course_n[r["course_id"]] < cap:
                r["stratum_slot"] = r["stratum_actual"]
                got[r["stratum_actual"]].append(r)
                course_n[r["course_id"]] += 1
        short = {n: target[n] - len(got[n]) for n in names if len(got[n]) < target[n]}
        backfill, queued = {}, []
        # backfill only when necessary: no candidates left, allow_backfill, or a stratum that cannot exist
        # (tertile cut points coincide, e.g. most matrices are 2x2 -> q1 == q2 -> no "medium" size)
        cuts = cuts_by_type[t]
        impossible = {names[1]} if mode == "tertile" and cuts and cuts[0] == cuts[1] and len(names) == 3 else set()
        fill = set(short) if (not unscreened or tc.get("allow_backfill")) else set(short) & impossible
        if fill:
            taken = {id(x) for g in got.values() for x in g}
            for n in [n for n in names if n in fill]:
                i = names.index(n)
                for m in sorted((m for m in names if m != n), key=lambda m: abs(names.index(m) - i)):
                    for r in known:
                        if short[n] == 0:
                            break
                        if r["stratum_actual"] == m and id(r) not in taken and course_n[r["course_id"]] < cap:
                            r["stratum_slot"] = n
                            got[n].append(r)
                            taken.add(id(r))
                            course_n[r["course_id"]] += 1
                            short[n] -= 1
                            backfill[f"{m}->{n}"] = backfill.get(f"{m}->{n}", 0) + 1
            short = {k: v for k, v in short.items() if v}
        if short and not (not unscreened or tc.get("allow_backfill")):
            short_q = {k: v for k, v in short.items() if k not in impossible}
            n_known = collections.Counter(r["stratum_actual"] for r in known)
            # usable yield: kept, not excluded by a rule, stratum known
            keep_rate = max(len(known) / len(screened), 0.05) if screened else 0.6
            need = 0
            for n, s in short_q.items():
                if known and n_known[n]:
                    p = n_known[n] / len(known)
                else:
                    p = 1 / len(names) if mode == "tertile" else next(x["share"] for x in strata if x["name"] == n)
                need = max(need, math.ceil(s / (p * keep_rate) * tc["oversample"]))
            need = min(need, math.ceil(tc["queue_cap_factor"] * sum(short_q.values()) / keep_rate))
            for r in unscreened:
                if len(queued) >= need:
                    break
                if course_n[r["course_id"]] < cap:
                    queued.append(r)
                    course_n[r["course_id"]] += 1
        sel = [r for n in names for r in got[n]]
        gold_n = largest_remainder(round(quota[t] * tc["gold_ir_ratio"]), [target[n] for n in names])
        for n, g in zip(names, gold_n):
            for k, r in enumerate(got[n]):
                r["gold_ir"] = int(k < g)
        sel.sort(key=lambda r: r["order"])
        for k, r in enumerate(sel, 1):
            r.update(test_id=f"BM-{t}-{k:03d}", status="selected")
            selected.append(r)
        for r in queued:
            r.update(test_id="", status="queued_for_screening", gold_ir="", stratum_slot="")
            queue.append(r)
        report[t] = dict(quota=quota[t], pool=len(rows), screened=len(screened), known=len(known), excluded=n_excluded,
                         target=target, got={n: len(got[n]) for n in names}, short=short, queued=len(queued),
                         unscreened=len(unscreened), gold=sum(r["gold_ir"] for r in sel), backfill=backfill,
                         complete=not short, cuts=cuts, impossible=sorted(impossible))
    return selected, queue, report, course_n


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def write_outputs(cfg, selected, queue, report, course_n, log: dict | None = None):
    tc = cfg["testset"]
    out = resolve(tc["out_dir"])
    os.makedirs(out, exist_ok=True)
    cols = ["test_id", "status", "type", "stratum_slot", "stratum_actual", "size", "gold_ir", "ir_status",
            "schema_version", "screen", "order", "vlm_category", "split", "course_id", "segment_id", "slide", "region",
            "bbox_x1", "bbox_y1", "bbox_x2", "bbox_y2", "crop_path", "slide_path", "description"]
    tord = list(tc["quota"])
    key = lambda r: (tord.index(r["type"]), r["order"])
    write_csv(os.path.join(out, "testset_manifest.csv"), sorted(selected, key=key) + sorted(queue, key=key), cols)
    write_csv(os.path.join(out, "screening_queue.csv"), sorted(queue, key=key), cols)
    courses = collections.defaultdict(collections.Counter)
    for r in selected + queue:
        courses[r["course_id"]][r["status"]] += 1
    write_csv(os.path.join(out, "testset_courses.csv"),
              [dict(course_id=c, n_selected=v["selected"], n_queued=v["queued_for_screening"]) for c, v in sorted(courses.items())],
              ["course_id", "n_selected", "n_queued"])
    # S08.2 exclusion list: every course that holds a selected test figure, one id per line
    test_courses = sorted({r["course_id"] for r in selected}, key=lambda c: (len(c), c))
    open(os.path.join(out, "courses.txt"), "w", encoding="utf-8").write("\n".join(test_courses) + "\n")
    log = load_screen_log(cfg) if log is None else log
    with open(os.path.join(out, "testset_prelabel.jsonl"), "w", encoding="utf-8") as f:
        for r in sorted(selected, key=key):
            rec = log[r["crop_path"]]
            f.write(json.dumps(dict(test_id=r["test_id"], type=r["type"], stratum_slot=r["stratum_slot"],
                                    stratum_actual=r["stratum_actual"], size=r["size"], gold_ir=r["gold_ir"],
                                    source={k: r[k] for k in ("course_id", "split", "slide", "slide_path", "crop_path")}
                                    | {"bbox_0_1000": [int(r[k]) for k in ("bbox_x1", "bbox_y1", "bbox_x2", "bbox_y2")]},
                                    typeir=rec["typeir"], provenance=rec.get("provenance", {})), ensure_ascii=False) + "\n")

    names = [s["name"] for s in tc["strata"]]
    mode = tc.get("strata_mode", "fixed")
    hdr = " | ".join(f"{n} 目標/已選" for n in names)
    rule = ("類型內節點數三分位數（每類的切點見下表）" if mode == "tertile" else
            "、".join(f"{s['name']} " + (f"≤{s['max']}" if s['max'] else f">{tc['strata'][-2]['max']}") for s in tc["strata"]))
    md = ["# 1,000 張測試集分配（Business & Management）", "",
          f"由 `python -m data_pipeline.sample_testset` 依 `{cfg['_config_path']}` 產生（seed {cfg['seed']}）。",
          f"分層：{rule}，比例 " + ":".join(str(int(s["share"] * 10)) for s in tc["strata"])
          + f"；每堂課最多 {tc['per_course_max']} 張；完整標註 IR 比例 {tc['gold_ir_ratio']:.0%}。"
          + "TypeIR 全部是預標註草稿，不是標準答案。", "",
          f"| 類型 | 配額 | {hdr} | 已選 | 缺 | 待篩選佇列 | 完整標註 IR | 狀態 |",
          "|---|---:|" + "---:|" * len(names) + "---:|---:|---:|---:|---|"]
    tot = collections.Counter()
    for t in tc["quota"]:
        r = report[t]
        sel = sum(r["got"].values())
        short = sum(r["short"].values())
        tot.update(quota=r["quota"], sel=sel, short=short, queued=r["queued"], gold=r["gold"])
        state = "完成" if r["complete"] else ("待篩選" if r["queued"] else "候選用盡")
        if r["impossible"]:
            state += f"（切點重合，{'/'.join(r['impossible'])} 層不存在）"
        if r["backfill"]:
            state += "（跨層補足：" + ", ".join(f"{k} {v}" for k, v in r["backfill"].items()) + "）"
        md.append(f"| {t} | {r['quota']} | " + " | ".join(f"{r['target'][n]}/{r['got'][n]}" for n in names)
                  + f" | {sel} | {short} | {r['queued']} | {r['gold']} | {state} |")
    md.append(f"| **合計** | **{tot['quota']}** | " + " | ".join("" for _ in names)
              + f" | **{tot['sel']}** | **{tot['short']}** | **{tot['queued']}** | **{tot['gold']}** | |")
    md += ["", "## 來源與分層切點", "",
           "| 類型 | 母體（去重） | 已篩選 | 保留且有 TypeIR | 規則排除 | 未篩選 | 切點 q1 / q2 |", "|---|---:|---:|---:|---:|---:|---|"]
    for t in tc["quota"]:
        r = report[t]
        cuts = f"≤{r['cuts'][0]} / ≤{r['cuts'][1]}" if r["cuts"] else ("—" if mode == "tertile" else "固定")
        md.append(f"| {t} | {r['pool']} | {r['screened']} | {r['known']} | {r['excluded']} | {r['unscreened']} | {cuts} |")
    n_courses = len({r["course_id"] for r in selected + queue})
    ex = {t: v for t, v in (tc.get("exclude") or {}).items()}
    md += ["", f"- 課程數：{n_courses}（已選＋佇列）；單課最多 {max(course_n.values()) if course_n else 0} 張。"
           "清單在 `testset_courses.csv`，S08.2 依此排除弱監督課程。",
           f"- 排除規則：{ex}。",
           "- 切點由目前已保留的圖計算，篩選更多圖之後可能移動；`stratum_actual` 是圖本身所在的層，"
           "`stratum_slot` 是它占用的配額層（跨層補足時兩者不同）。",
           "- 已選圖與 TypeIR 草稿在 `testset_prelabel.jsonl`；S06 人工修正後才是標準答案。"]
    md += ["", "## 檔案雜湊（SHA-256）", "",
           "用 `sha256sum index/testset_v2/<檔名>` 核對；manifest 改變代表測試集版本改變。", "",
           "| 檔案 | SHA-256 |", "|---|---|"]
    md += [f"| `{f}` | `{sha256_file(os.path.join(out, f))}` |"
           for f in ("testset_manifest.csv", "testset_prelabel.jsonl", "courses.txt")]
    open(os.path.join(out, "allocation.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")
    return out, dict(selected=tot["sel"], short=tot["short"], queued=tot["queued"], gold_ir=tot["gold"],
                     courses=n_courses)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--config", default="configs/testset.yaml")
    ap.add_argument("--set", action="append", default=[])
    ap.add_argument("--check-counts", action="store_true")
    a = ap.parse_args()
    cfg = load_config(a.config, a.set)
    set_seed(int(cfg["seed"]))
    if a.check_counts:
        raise SystemExit(0 if check_counts(cfg) else 1)
    with start_run("sample_testset", cfg) as tr:
        out, metrics = write_outputs(cfg, *allocate(cfg))
        tr.log_metrics(metrics)
        tr.log_artifact(os.path.join(out, "allocation.md"))
    print(open(os.path.join(out, "allocation.md"), encoding="utf-8").read())


if __name__ == "__main__":
    main()
