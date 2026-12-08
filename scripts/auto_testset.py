"""Fully automatic variant of the CS 1,000-figure test set: VLM screening + structured ground-truth annotation.

No human in the loop (the manual variant is scripts/make_testset.py; both use the same candidate order,
index/testset/candidates.csv = per class shuffled with seed 2026, max 2 per course, reserve after the screened batch).

Per candidate, in sampling order, until each class reaches its quota:
  1. screen    - VLM judge on the crop: true type, legible, complete, too simple -> keep or one removal reason
                 (same reason codes as the manual protocol)
  2. annotate  - VLM fills a type-specific JSON schema (Ollama structured output)
  3. validate  - deterministic checks (ids unique, edges point to existing nodes, row/col indices, value counts,
                 tree has no cycles, pie sums ...). On errors the model gets one retry with the error list.
                 Too little structure (e.g. < 3 nodes) -> too_simple; still invalid -> annotation_failed.
Classes are processed round-robin so partial runs stay balanced. Resumable: index/testset_auto/log.jsonl.

  .venv/bin/python scripts/auto_testset.py run [--limit N]    # screen + annotate (resumes)
  .venv/bin/python scripts/auto_testset.py status
  .venv/bin/python scripts/auto_testset.py finalize            # -> testset_auto_1000/ + summary
Note: labels are model-generated ("silver"); if the same model is later evaluated on them, results are optimistic.
"""
import argparse, collections, csv, json, os, shutil, sys, time
from ollama import ResponseError

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_testset import QUOTA, TYPES, read_csv, write_csv  # noqa: E402
from vlm_regions import BASE_URL, MODEL, crop  # noqa: E402
import base64, io  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IDX = os.path.join(ROOT, "index")
# per-domain settings (--domain). Both domains store the structured representation under "typeir".
DOMAINS = {
    "cs": dict(name="CS", cands=os.path.join(IDX, "testset", "candidates.csv"), out=os.path.join(IDX, "testset_auto"),
               final=os.path.join(ROOT, "testset_auto_1000"), prefix="CS-A", key="typeir",
               quota=dict(matrix=137, architecture=213)),
    "business": dict(name="Business & Management", cands=os.path.join(IDX, "testset_business", "candidates.csv"),
                     out=os.path.join(IDX, "testset_auto_business"), final=os.path.join(ROOT, "testset_auto_business_1000"),
                     prefix="BM-A", key="typeir", quota={}),
}
CFG = DOMAINS["cs"]
OUT, FINAL_DIR = CFG["out"], CFG["final"]
# matrix has only 227 candidates and 137 passed screening (2026-12-01); per the user's choice its 13 missing
# slots go to architecture (largest pool, highest keep rate). Total stays 1,000.
BASE_QUOTA = QUOTA
QUOTA = dict(BASE_QUOTA, **CFG["quota"])  # summary.md states this


def configure(domain):
    global CFG, OUT, FINAL_DIR, QUOTA
    CFG = DOMAINS[domain]
    OUT, FINAL_DIR = CFG["out"], CFG["final"]
    QUOTA = dict(BASE_QUOTA, **CFG["quota"])
NUM_CTX = 8192  # must equal the num_ctx of any other job using the model (step 4), else Ollama reloads it

TYPE_DEF = {
    "flowchart": "flowchart / process flow: steps (boxes) connected by arrows, possibly decisions with branches",
    "architecture": "architecture / block diagram: system components, modules or layers and their connections",
    "cycle": "cycle diagram: stages arranged in a closed loop that repeats",
    "matrix": "matrix / comparison grid: 2x2 quadrant chart, SWOT grid or a grid comparing items along two dimensions",
    "bar_chart": "bar or column chart (vertical, horizontal, grouped or stacked)",
    "pie_chart": "pie or donut chart",
    "line_chart": "line or area chart with data points on axes",
    "hierarchy": "tree / hierarchy / org chart: parent-child structure",
}
OTHER = ["other_diagram", "other_chart", "table", "not_figure"]
REASONS = [  # code, definition (same as manual protocol + annotation_failed)
    ("keep", "valid, legible figure of the labeled type, annotated and validated"),
    ("misclassified", "a figure, but not of the labeled type (judge's true type recorded)"),
    ("not_figure", "screenshot, photo, decorative art or plain text that passed the step-4 filter"),
    ("blurry", "too low-resolution or blurry to read labels / values"),
    ("too_simple", "too little structure (judge, or structural rule: see MIN_STRUCT)"),
    ("bad_crop", "crop cuts off part of the figure or contains several unrelated figures"),
    ("annotation_failed", "annotation violated the schema rules after one retry, or the model output was unparseable (runaway generation)"),
]

SCREEN_SCHEMA = {
    "type": "object",
    "properties": {
        "true_type": {"type": "string", "enum": list(TYPE_DEF) + OTHER},
        "legible": {"type": "boolean"}, "complete": {"type": "boolean"}, "too_simple": {"type": "boolean"},
        "reason": {"type": "string"},
    },
    "required": ["true_type", "legible", "complete", "too_simple", "reason"], "additionalProperties": False,
}
SCREEN_PROMPT = ("This image was cropped from a lecture slide. Judge it strictly.\n"
                 "true_type: the single best type:\n" + "\n".join(f"- {k}: {v}" for k, v in TYPE_DEF.items())
                 + "\n- other_diagram: any other diagram (concept map, Venn, timeline, network graph, UML ...)"
                 "\n- other_chart: any other quantitative chart (scatter, histogram, radar ...)"
                 "\n- table: an ordinary data table"
                 "\n- not_figure: screenshot, photo, decorative art, logo, or only text/code\n"
                 "legible: false if most labels or values cannot be read.\n"
                 "complete: false if the crop cuts off part of the figure or contains several unrelated figures.\n"
                 "too_simple: true if it has too little structure to be useful, e.g. only two boxes and one arrow, "
                 "a single bar, a single line segment, a pie with one slice.\n"
                 "reason: at most 12 words.")

S, N, B = {"type": "string"}, {"type": ["number", "null"]}, {"type": "boolean"}


def obj(props, req=None):
    return {"type": "object", "properties": props, "required": req or list(props), "additionalProperties": False}


def arr(item):
    return {"type": "array", "items": item}


AXIS = obj({"label": S, "unit": S})
VALUE_SOURCE = {"type": "string", "enum": ["labeled", "estimated", "mixed"]}
SCHEMAS = {
    "hierarchy": obj({"title": S, "nodes": arr(obj({"id": S, "label": S})),
                      "edges": arr(obj({"parent": S, "child": S}))}),
    "flowchart": obj({"title": S,
                      "nodes": arr(obj({"id": S, "label": S, "shape": {"type": "string", "enum": [
                          "start_end", "process", "decision", "input_output", "data", "subprocess", "connector", "other"]}})),
                      "edges": arr(obj({"source": S, "target": S, "condition": S}))}),
    "architecture": obj({"title": S,
                         "groups": arr(obj({"id": S, "label": S, "parent": S})),
                         "components": arr(obj({"id": S, "label": S, "group": S})),
                         "connections": arr(obj({"source": S, "target": S, "label": S, "directed": B}))}),
    "cycle": obj({"title": S, "center_label": S,
                  "direction": {"type": "string", "enum": ["clockwise", "counterclockwise", "unknown"]},
                  "stages": arr(obj({"id": S, "label": S})),
                  "extra_edges": arr(obj({"source": S, "target": S, "label": S}))}),
    "matrix": obj({"title": S, "kind": {"type": "string", "enum": ["quadrant_2x2", "comparison_grid", "other_grid"]},
                   "x_axis": obj({"label": S, "low": S, "high": S}), "y_axis": obj({"label": S, "low": S, "high": S}),
                   "row_labels": arr(S), "col_labels": arr(S),
                   "cells": arr(obj({"row": {"type": "integer"}, "col": {"type": "integer"}, "text": S}))}),
    "bar_chart": obj({"title": S, "orientation": {"type": "string", "enum": ["vertical", "horizontal"]},
                      "layout": {"type": "string", "enum": ["single", "grouped", "stacked"]},
                      "category_axis": AXIS, "value_axis": AXIS, "categories": arr(S),
                      "series": arr(obj({"name": S, "values": arr(N)})), "value_source": VALUE_SOURCE}),
    "pie_chart": obj({"title": S, "kind": {"type": "string", "enum": ["pie", "donut"]}, "unit": S,
                      "slices": arr(obj({"label": S, "value": N})), "value_source": VALUE_SOURCE}),
    "line_chart": obj({"title": S,
                       "x_axis": obj({"label": S, "unit": S, "scale": {"type": "string", "enum": ["numeric", "time", "categorical"]}}),
                       "y_axis": AXIS, "series": arr(obj({"name": S, "points": arr(obj({"x": S, "y": N}))})),
                       "value_source": VALUE_SOURCE}),
}
GUIDE = {
    "hierarchy": "One node per box; edges from parent to child. Levels are derived from the edges (root = 0).",
    "flowchart": "One node per box/shape with its shape kind. One directed edge per arrow, source -> target. "
                 "condition = the label on the arrow (e.g. Yes / No / x>0), empty string if none.",
    "architecture": "components = labeled boxes/modules; groups = enclosing containers, layers or tiers "
                    "(parent = id of the enclosing group or \"\"). component.group = id of its innermost group or \"\". "
                    "connections = lines/arrows between components or groups; directed = has an arrowhead.",
    "cycle": "stages in loop order following the arrows, starting from the top-most stage. "
             "center_label = text in the middle (\"\" if none). extra_edges = arrows that are not part of the main loop.",
    "matrix": "row_labels top to bottom, col_labels left to right (\"\" for unlabeled). cells: 0-based row/col index "
              "and the full text in that cell. For a 2x2 quadrant chart also fill x_axis / y_axis (low/high ends).",
    "bar_chart": "categories along the category axis in order; one series per legend entry (name \"\" if single); "
                 "values aligned with categories, null if a bar is absent. Read printed data labels when present "
                 "(value_source=labeled), otherwise estimate from the axis (estimated).",
    "pie_chart": "slices clockwise from the top; value as printed (percent or absolute; unit e.g. \"%\"), "
                 "null if not readable.",
    "line_chart": "one series per line; points left to right with x as printed on the axis (string) and y read from "
                  "the labels or estimated from the axis.",
}
MIN_STRUCT = {"hierarchy": "≥3 nodes, ≥2 edges", "flowchart": "≥3 nodes, ≥2 edges", "architecture": "≥3 components",
              "cycle": "≥3 stages", "matrix": "≥2 rows and ≥2 columns, ≥3 non-empty cells",
              "bar_chart": "≥3 bars", "pie_chart": "≥2 slices", "line_chart": "≥3 points in total"}


def annotate_prompt(t):
    return (f"This image is a {TYPE_DEF[t]} cropped from a lecture slide. Transcribe it into the JSON structure.\n"
            f"{GUIDE[t]}\nUse the exact text shown in the figure (keep the original language). "
            "Ids are short strings like n1, n2 ... and must be unique. title = the figure's own title, \"\" if none. "
            "Do not invent elements that are not visible.")


def validate(t, a):
    """-> (errors, too_simple, derived)"""
    e, d = [], {}

    def ids(items, what):
        s = [x["id"] for x in items]
        if len(s) != len(set(s)):
            e.append(f"duplicate {what} ids")
        return set(s)

    def refs(edges, keys, valid, what):
        for x in edges:
            for k in keys:
                if x[k] not in valid:
                    e.append(f"{what} {k}={x[k]!r} is not an existing id")

    if t == "hierarchy":
        v = ids(a["nodes"], "node"); refs(a["edges"], ["parent", "child"], v, "edge")
        par = collections.defaultdict(list)
        for x in a["edges"]:
            par[x["child"]].append(x["parent"])
        if any(len(p) > 1 for p in par.values()):
            e.append("a node has more than one parent")
        roots = [n for n in v if n not in par]
        if not roots:
            e.append("no root (cycle)")
        lvl, frontier = {r: 0 for r in roots}, list(roots)
        kids = collections.defaultdict(list)
        for x in a["edges"]:
            kids[x["parent"]].append(x["child"])
        while frontier:
            n = frontier.pop()
            for c in kids[n]:
                if c in lvl:
                    e.append("cycle in hierarchy"); frontier = []; break
                lvl[c] = lvl[n] + 1; frontier.append(c)
        d["levels"] = lvl; d["depth"] = max(lvl.values(), default=0)
        simple = len(v) < 3 or len(a["edges"]) < 2
    elif t == "flowchart":
        v = ids(a["nodes"], "node"); refs(a["edges"], ["source", "target"], v, "edge")
        simple = len(v) < 3 or len(a["edges"]) < 2
        d["n_decisions"] = sum(n["shape"] == "decision" for n in a["nodes"])
    elif t == "architecture":
        g = ids(a["groups"], "group"); c = ids(a["components"], "component")
        if g & c:
            e.append("group and component ids overlap")
        for x in a["groups"]:
            if x["parent"] and x["parent"] not in g:
                e.append(f"group parent {x['parent']!r} is not a group id")
        for x in a["components"]:
            if x["group"] and x["group"] not in g:
                e.append(f"component group {x['group']!r} is not a group id")
        refs(a["connections"], ["source", "target"], g | c, "connection")
        simple = len(c) < 3
    elif t == "cycle":
        v = ids(a["stages"], "stage"); refs(a["extra_edges"], ["source", "target"], v, "extra_edge")
        simple = len(v) < 3
    elif t == "matrix":
        R, C = len(a["row_labels"]), len(a["col_labels"])
        R = max(R, 1 + max((x["row"] for x in a["cells"]), default=-1)) if not a["row_labels"] else R
        C = max(C, 1 + max((x["col"] for x in a["cells"]), default=-1)) if not a["col_labels"] else C
        for x in a["cells"]:
            if not (0 <= x["row"] < R and 0 <= x["col"] < C):
                e.append(f"cell ({x['row']},{x['col']}) outside {R}x{C} grid")
        if len({(x["row"], x["col"]) for x in a["cells"]}) != len(a["cells"]):
            e.append("duplicate cell positions")
        d["shape"] = [R, C]
        simple = R < 2 or C < 2 or sum(bool(x["text"].strip()) for x in a["cells"]) < 3
    elif t == "bar_chart":
        k = len(a["categories"])
        for s in a["series"]:
            if len(s["values"]) != k:
                e.append(f"series {s['name']!r} has {len(s['values'])} values for {k} categories")
        if not a["series"]:
            e.append("no series")
        simple = sum(v is not None for s in a["series"] for v in s["values"]) < 3
    elif t == "pie_chart":
        vals = [s["value"] for s in a["slices"] if s["value"] is not None]
        if a["unit"].strip() == "%" and len(vals) == len(a["slices"]) and vals and abs(sum(vals) - 100) > 5:
            e.append(f"percent slices sum to {sum(vals):g}, not ~100")
        d["value_sum"] = sum(vals)
        simple = len(a["slices"]) < 2
    elif t == "line_chart":
        if not a["series"]:
            e.append("no series")
        simple = sum(len(s["points"]) for s in a["series"]) < 3
    return e, simple, d


_models = {}


def model(fmt_key, schema):
    if fmt_key not in _models:
        from langchain_ollama import ChatOllama
        _models[fmt_key] = ChatOllama(model=MODEL, base_url=BASE_URL, temperature=0, format=schema, reasoning=False,
                                      num_ctx=NUM_CTX, num_predict=4096)
    return _models[fmt_key]


def ask(fmt_key, schema, prompt, b64):
    msg = {"role": "user", "content": [{"type": "text", "text": prompt},
                                      {"type": "image_url", "image_url": f"data:image/jpeg;base64,{b64}"}]}
    return json.loads(model(fmt_key, schema).invoke([msg]).content)


def figure(c):
    """Cut the figure from the original slide (same bbox + crop() as step 4); no dependency on crops/."""
    return crop(os.path.join(ROOT, c["slide_path"]), [int(c[k]) for k in ["bbox_x1", "bbox_y1", "bbox_x2", "bbox_y2"]])


def process(c):
    t = c["target_type"]
    im = figure(c).convert("RGB")
    if max(im.size) > 1024:
        im.thumbnail((1024, 1024))
    buf = io.BytesIO(); im.save(buf, format="JPEG", quality=90)
    b64 = base64.b64encode(buf.getvalue()).decode()
    rec = dict(crop_path=c["crop_path"], target_type=t, order=int(c["order"]))
    s = ask("screen", SCREEN_SCHEMA, SCREEN_PROMPT, b64)
    rec["screen"] = s
    if s["true_type"] == "not_figure":
        rec["decision"] = "not_figure"
    elif s["true_type"] != t:
        rec["decision"] = "misclassified"
    elif not s["legible"]:
        rec["decision"] = "blurry"
    elif not s["complete"]:
        rec["decision"] = "bad_crop"
    elif s["too_simple"]:
        rec["decision"] = "too_simple"
    if "decision" in rec:
        return rec
    prompt = annotate_prompt(t)
    a = ask(t, SCHEMAS[t], prompt, b64)
    errs, simple, derived = validate(t, a)
    rec["retried"] = bool(errs)
    if errs:
        rec["first_errors"] = errs
        a = ask(t, SCHEMAS[t], prompt + "\nA previous attempt had these errors, avoid them:\n- " + "\n- ".join(errs), b64)
        errs, simple, derived = validate(t, a)
    rec.update(annotation=a, derived=derived, errors=errs)
    rec["decision"] = "annotation_failed" if errs else "too_simple" if simple else "keep"
    if rec["decision"] == "too_simple":
        rec["too_simple_rule"] = MIN_STRUCT[t]
    return rec


def load_log():
    p = os.path.join(OUT, "log.jsonl")
    return {r["crop_path"]: r for r in map(json.loads, open(p, encoding="utf-8"))} if os.path.exists(p) else {}


def queue(cands, log):
    """Round-robin over classes, each in sampling order, skipping classes that reached the quota."""
    per = {t: sorted((c for c in cands if c["target_type"] == t), key=lambda c: int(c["order"])) for t in TYPES}
    kept = collections.Counter(r["target_type"] for r in log.values() if r["decision"] == "keep")
    pos = dict.fromkeys(TYPES, 0)
    while True:
        active = [t for t in TYPES if kept[t] < QUOTA[t] and pos[t] < len(per[t])]
        if not active:
            return
        for t in active:
            c = per[t][pos[t]]; pos[t] += 1
            if c["crop_path"] in log:
                continue
            r = yield c
            if r and r["decision"] == "keep":
                kept[t] += 1


def run(limit):
    os.makedirs(OUT, exist_ok=True)
    cands = read_csv(CFG["cands"])
    log = load_log()
    print(f"model {MODEL}, already processed {len(log)}", flush=True)
    q, n, t0 = queue(cands, log), 0, time.time()
    c = next(q, None)
    with open(os.path.join(OUT, "log.jsonl"), "a", encoding="utf-8") as f:
        while c is not None and (not limit or n < limit):
            try:
                r = process(c)
            except (json.JSONDecodeError, ResponseError) as ex:  # runaway generation (deterministic at temp 0)
                print(f"ERR {c['crop_path']}: {type(ex).__name__}: {ex}", flush=True)
                r = dict(crop_path=c["crop_path"], target_type=c["target_type"], order=int(c["order"]), screen={},
                         decision="annotation_failed", errors=[f"unparseable model output: {type(ex).__name__}: {ex}"[:300]])
            except Exception as ex:  # transient (connection ...) -> retried on the next run
                print(f"ERR {c['crop_path']}: {type(ex).__name__}: {ex}", flush=True); time.sleep(3)
                c = q.send(None); continue
            f.write(json.dumps(r, ensure_ascii=False) + "\n"); f.flush()
            n += 1
            if n % 10 == 0 or limit:
                print(f"[{n}] {(time.time()-t0)/n:.1f}s/fig | {r['target_type']} {r['decision']} "
                      f"{r['screen'].get('reason', '')}", flush=True)
            try:
                c = q.send(r)
            except StopIteration:
                c = None
    status()


def status():
    log = load_log()
    print(f"{'type':13s} {'done':>5s} {'keep':>9s}  removed")
    for t in TYPES:
        c = collections.Counter(r["decision"] for r in log.values() if r["target_type"] == t)
        print(f"{t:13s} {sum(c.values()):5d} {c['keep']:4d}/{QUOTA[t]:<4d}  "
              + ", ".join(f"{k}:{v}" for k, v in c.most_common() if k != "keep"))


def finalize():
    log = sorted(load_log().values(), key=lambda r: (TYPES.index(r["target_type"]), r["order"]))
    cands = {c["crop_path"]: c for c in read_csv(CFG["cands"])}
    kept = collections.Counter()
    final, rows = [], []
    for r in log:
        dec = r["decision"]
        if dec == "keep":
            kept[r["target_type"]] += 1
            if kept[r["target_type"]] > QUOTA[r["target_type"]]:
                dec = "surplus"
        c = cands[r["crop_path"]]
        row = dict(c, decision=dec, judge_true_type=r["screen"].get("true_type", ""), judge_reason=r["screen"].get("reason", ""),
                   retried=int(r.get("retried", False)), errors="; ".join(r.get("errors", [])))
        rows.append(row)
        if dec == "keep":
            final.append((row, r))
    short = {t: QUOTA[t] - min(kept[t], QUOTA[t]) for t in TYPES if kept[t] < QUOTA[t]}
    cols = ["target_type", "order", "over_cap", "decision", "judge_true_type", "judge_reason", "retried", "errors",
            "split", "course_id", "segment_id", "slide", "region", "bbox_x1", "bbox_y1", "bbox_x2", "bbox_y2",
            "crop_path", "slide_path"]
    write_csv(os.path.join(OUT, "screening_log.csv"), rows, cols)
    if short:
        print("NOT FINAL - shortfall:", short); return
    if os.path.isdir(FINAL_DIR):
        shutil.rmtree(FINAL_DIR)
    with open(os.path.join(FINAL_DIR + "_annotations.jsonl"), "w", encoding="utf-8") as fa:
        for i, (row, r) in enumerate(final, 1):
            fid = f"{CFG['prefix']}{i:04d}"
            d = os.path.join(FINAL_DIR, row["target_type"]); os.makedirs(d, exist_ok=True)
            img = os.path.join(d, f"{fid}.png")
            figure(row).save(img)
            gt = dict(figure_id=fid, type=row["target_type"], image=os.path.relpath(img, ROOT),
                      source=dict(course_id=row["course_id"], split=row["split"], slide=row["slide"],
                                  slide_path=row["slide_path"], crop_path=row["crop_path"],
                                  bbox_0_1000=[int(row[k]) for k in ["bbox_x1", "bbox_y1", "bbox_x2", "bbox_y2"]]),
                      **{CFG["key"]: r["annotation"]}, derived=r["derived"],
                      provenance=dict(annotator=MODEL, method="auto: screen + structured annotation + rule validation",
                                      retried=r.get("retried", False)))
            json.dump(gt, open(os.path.join(d, f"{fid}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
            fa.write(json.dumps(gt, ensure_ascii=False) + "\n")
            row["figure_id"], row["file"] = fid, gt["image"]
    write_csv(os.path.join(FINAL_DIR, "labels.csv"), [r for r, _ in final], ["figure_id", "file"] + cols)
    reasons = [k for k, _ in REASONS if k != "keep"]
    lines = ["| type | processed | " + " | ".join(reasons) + " | kept | surplus | final | retried |", "|---" * (len(reasons) + 6) + "|"]
    tot = collections.Counter()
    for t in TYPES:
        c = collections.Counter(r["decision"] for r in rows if r["target_type"] == t)
        n = sum(c.values()); rt = sum(int(r["retried"]) for r in rows if r["target_type"] == t and r["decision"] == "keep")
        vals = [n] + [c[x] for x in reasons] + [c["keep"] + c["surplus"], c["surplus"], c["keep"], rt]
        keys = ["n"] + reasons + ["kept", "surplus", "final", "retried"]
        tot.update(dict(zip(keys, vals)))
        lines.append(f"| {t} | " + " | ".join(map(str, vals)) + " |")
    lines.append("| **total** | " + " | ".join(str(tot[k]) for k in keys) + " |")
    quotas = ", ".join(f"{t} {q}" for t, q in QUOTA.items())
    md = (f"# {CFG['name']} test set (automatic) screening summary\n\nScreening, annotation and validation by {MODEL} "
          "(no human review). Candidate order identical to the manual protocol (seed 2026, max 2 per course per class); "
          f"candidates processed in that order until each quota was met. Quotas: {quotas}."
          + (" matrix was planned at 150 but its pool (227 candidates) was exhausted with 137 kept, so the 13 slots went "
             "to architecture." if CFG["prefix"] == "CS-A" else "")
          + " Each figure's structured intermediate representation (TypeIR) follows the type-specific JSON schema in "
          "scripts/auto_testset.py (SCHEMAS).\n\n" + "\n".join(lines)
          + "\n\nRemoval reasons:\n" + "\n".join(f"- `{k}`: {v}" for k, v in REASONS)
          + "\n\nStructural too_simple rule:\n" + "\n".join(f"- {t}: {v}" for t, v in MIN_STRUCT.items()) + "\n")
    open(os.path.join(OUT, "summary.md"), "w", encoding="utf-8").write(md)
    print(md); print(f"final {len(final)} figures -> {FINAL_DIR}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["run", "status", "finalize"])
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--domain", choices=list(DOMAINS), default="cs")
    a = ap.parse_args()
    configure(a.domain)
    run(a.limit) if a.cmd == "run" else status() if a.cmd == "status" else finalize()
