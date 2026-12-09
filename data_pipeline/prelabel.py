"""Screening + TypeIR prelabel drafts for the test-set queue (S06.1 groundwork; formal ir-1.0 output).

  .venv/bin/python -m data_pipeline.prelabel import-legacy   # earlier auto_testset results -> prelabel log (ir-1.0)
  .venv/bin/python -m data_pipeline.prelabel trial [--n 20]  # VRAM and seconds per figure on this GPU
  .venv/bin/python -m data_pipeline.prelabel run             # background job: queue -> screen -> TypeIR -> re-allocate
  .venv/bin/python -m data_pipeline.prelabel status

Per candidate (configs/prelabel.yaml):
  1. crop the figure from the original slide (bbox of step 4, pad 0.01), longest side <= max_image_side
  2. screen: true type, legible, complete, too simple   -> reject reasons as in auto_testset
  3. TypeIR: constrained decoding with src/ir/schema.py generation_schema(type); schema_version / type added by
     code; validated against the Pydantic model; one retry with the errors; still invalid -> annotation_failed
  4. too_simple structural rule (MIN_STRUCT)
Every call has num_predict = max_tokens (a looping generation stops there; done_reason "length" is recorded and
the output is rejected) and a request timeout.
The log (append-only JSONL, one line per candidate, flushed per line) is the resume point: a restarted run skips
every crop_path already in it. A lock file prevents two runs at once.
`run` repeats: allocate (data_pipeline/sample_testset.py) -> process the queue -> allocate again, until the queue
is empty (all types complete or out of candidates) or max_rounds.
Every TypeIR written here is a prelabel draft: provenance.status = "prelabel_draft", is_gold = false; S06 corrects it.
"""
from __future__ import annotations

import argparse
import base64
import collections
import datetime as dt
import io
import json
import os
import signal
import statistics
import subprocess
import sys
import threading
import time

from PIL import Image

from data_pipeline import sample_testset as st
from src.common.config import ROOT, load_config, resolve, set_seed
from src.common.tracking import start_run
from src.ir.schema import SCHEMA_VERSION, from_legacy, generation_schema, validation_errors

PROMPT_VERSION = "p2"  # p2: venn items must not repeat the circle labels (trial 2026-12-09)
TYPE_DEF = {
    "flowchart": "flowchart / process flow: steps (boxes) connected by arrows, possibly decisions with branches",
    "architecture": "architecture / block diagram: system components, modules or layers and their connections",
    "hierarchy": "tree / hierarchy / org chart: parent-child structure",
    "timeline": "timeline: events or milestones placed along a time axis, in time order",
    "cycle": "cycle diagram: stages arranged in a closed loop that repeats",
    "matrix": "matrix / comparison grid: 2x2 quadrant chart, SWOT grid or a grid comparing items along two dimensions",
    "venn": "Venn / Euler diagram: overlapping or nested circles (sets) with labels",
    "bar_chart": "bar or column chart (vertical, horizontal, grouped or stacked)",
    "line_chart": "line or area chart with data points on axes",
    "pie_chart": "pie or donut chart",
    "table": "table: rows and columns of text or numbers",
}
OTHER = ["other_diagram", "other_chart", "not_figure"]
REASONS = [
    ("keep", "valid, legible figure of the labeled type, annotated and validated"),
    ("misclassified", "a figure, but not of the labeled type (judge's true type recorded)"),
    ("not_figure", "screenshot, photo, decorative art or plain text that passed the step-4 filter"),
    ("blurry", "too low-resolution or blurry to read labels / values"),
    ("too_simple", "too little structure (judge, or structural rule MIN_STRUCT)"),
    ("bad_crop", "crop cuts off part of the figure or contains several unrelated figures"),
    ("annotation_failed", "TypeIR invalid after one retry, unparseable, cut off at max_tokens, or timed out"),
]
SCREEN_SCHEMA = {
    "type": "object",
    "properties": {"true_type": {"type": "string", "enum": list(TYPE_DEF) + OTHER}, "legible": {"type": "boolean"},
                   "complete": {"type": "boolean"}, "too_simple": {"type": "boolean"}, "reason": {"type": "string"}},
    "required": ["true_type", "legible", "complete", "too_simple", "reason"], "additionalProperties": False,
}
SCREEN_PROMPT = ("This image was cropped from a lecture slide. Judge it strictly.\n"
                 "true_type: the single best type:\n" + "\n".join(f"- {k}: {v}" for k, v in TYPE_DEF.items())
                 + "\n- other_diagram: any other diagram (concept map, network graph, UML ...)"
                 "\n- other_chart: any other quantitative chart (scatter, histogram, radar ...)"
                 "\n- not_figure: screenshot, photo, decorative art, logo, or only text/code\n"
                 "legible: false if most labels or values cannot be read.\n"
                 "complete: false if the crop cuts off part of the figure or contains several unrelated figures.\n"
                 "too_simple: true if it has too little structure to be useful, e.g. only two boxes and one arrow, "
                 "a single bar, a single line segment, a pie with one slice, a table with one row.\n"
                 "reason: at most 12 words.")
GUIDE = {
    "hierarchy": "One node per box; edges from parent to child.",
    "flowchart": "One node per box/shape with its shape kind. One directed edge per arrow, source -> target. "
                 "condition = the label on the arrow (e.g. Yes / No / x>0), empty string if none.",
    "architecture": "components = labeled boxes/modules; groups = enclosing containers, layers or tiers "
                    "(parent = id of the enclosing group or \"\"). component.group = id of its innermost group or \"\". "
                    "connections = lines/arrows between components or groups; directed = has an arrowhead.",
    "timeline": "One event per marker, in time order as drawn (left to right or top to bottom). label = what happens; "
                "time = the date or period printed for it exactly as shown (\"\" if none). "
                "style.orientation = direction of the time axis.",
    "cycle": "stages in loop order following the arrows, starting from the top-most stage. "
             "center_label = text in the middle (\"\" if none). extra_edges = arrows that are not part of the main loop. "
             "style.direction = clockwise or counterclockwise.",
    "matrix": "row_labels top to bottom, col_labels left to right (\"\" for unlabeled). cells: 0-based row/col index "
              "and the full text in that cell. For a 2x2 quadrant chart also fill x_axis / y_axis (low/high ends).",
    "venn": "sets = one entry per circle/ellipse with its label. regions = every distinct area that contains text or is "
            "an overlap: sets = ids of ALL circles the area lies inside (an overlap of A and B -> [A, B]); "
            "items = the texts written in that area ([] if none); never repeat a circle's own label as an item. "
            "Each set combination appears once.",
    "bar_chart": "categories along the category axis in order; one series per legend entry (name \"\" if single); "
                 "values aligned with categories, null if a bar is absent. Read printed data labels when present "
                 "(value_source=labeled), otherwise estimate from the axis (estimated). style.orientation = bar direction.",
    "pie_chart": "slices clockwise from the top; value as printed (percent or absolute; unit e.g. \"%\"), "
                 "null if not readable. style.kind = pie or donut.",
    "line_chart": "one series per line; points left to right with x as printed on the axis (string) and y read from "
                  "the labels or estimated from the axis.",
    "table": "columns = header cells left to right (\"\" for an empty header cell). rows = data rows top to bottom; "
             "every row has exactly one cell per column, text exactly as printed (\"\" if empty; repeat the text of a "
             "merged cell). If there is no header row: style.header_row = false, columns = \"\" for each column, and "
             "all rows go in rows.",
}
MIN_STRUCT = {"hierarchy": "≥3 nodes, ≥2 edges", "flowchart": "≥3 nodes, ≥2 edges", "architecture": "≥3 components",
              "timeline": "≥3 events", "cycle": "≥3 stages", "matrix": "≥2 rows and ≥2 columns, ≥3 non-empty cells",
              "venn": "≥2 sets", "bar_chart": "≥3 bars", "pie_chart": "≥2 slices", "line_chart": "≥3 points in total",
              "table": "≥2 rows and ≥2 columns"}


def too_simple(t: str, a: dict) -> bool:
    if t in ("hierarchy", "flowchart"):
        return len(a["nodes"]) < 3 or len(a["edges"]) < 2
    if t == "architecture":
        return len(a["components"]) < 3
    if t == "timeline":
        return len(a["events"]) < 3
    if t == "cycle":
        return len(a["stages"]) < 3
    if t == "matrix":
        R = len(a["row_labels"]) or 1 + max((c["row"] for c in a["cells"]), default=-1)
        C = len(a["col_labels"]) or 1 + max((c["col"] for c in a["cells"]), default=-1)
        return R < 2 or C < 2 or sum(bool(c["text"].strip()) for c in a["cells"]) < 3
    if t == "venn":
        return len(a["sets"]) < 2
    if t == "bar_chart":
        return sum(v is not None for s in a["series"] for v in s["values"]) < 3
    if t == "pie_chart":
        return len(a["slices"]) < 2
    if t == "line_chart":
        return sum(len(s["points"]) for s in a["series"]) < 3
    if t == "table":
        return len(a["rows"]) < 2 or max([len(a["columns"])] + [len(r) for r in a["rows"]]) < 2
    return False


def annotate_prompt(t: str) -> str:
    return (f"This image is a {TYPE_DEF[t]} cropped from a lecture slide. Transcribe it into the JSON structure.\n"
            f"{GUIDE[t]}\nUse the exact text shown in the figure (keep the original language). "
            "Ids are short strings like n1, n2 ... and must be unique. title = the figure's own title, \"\" if none. "
            "Do not invent elements that are not visible.")


# ------------------------------------------------------------------------------------------------ model calls

class LLM:
    def __init__(self, pc: dict):
        import ollama
        self.pc = pc
        self.client = ollama.Client(host=pc["base_url"], timeout=pc["request_timeout_s"])

    def ask(self, schema: dict, prompt: str, b64: str, max_tokens: int) -> tuple[dict | None, dict]:
        """-> (parsed JSON or None, call info). Never raises for model-side failures."""
        t0 = time.time()
        info = {}
        try:
            r = self.client.chat(model=self.pc["model"], think=False, format=schema,
                                 messages=[{"role": "user", "content": prompt, "images": [b64]}],
                                 options={"temperature": self.pc["temperature"], "num_ctx": self.pc["num_ctx"],
                                          "num_predict": max_tokens}, keep_alive=self.pc["keep_alive"])
            info = dict(seconds=round(time.time() - t0, 2), eval_count=r.get("eval_count"),
                        prompt_eval_count=r.get("prompt_eval_count"), done_reason=r.get("done_reason"))
            if r.get("done_reason") == "length":
                info["error"] = f"cut off at max_tokens={max_tokens}"
                return None, info
            return json.loads(r["message"]["content"]), info
        except json.JSONDecodeError as ex:
            info["error"] = f"unparseable JSON: {ex}"
        except Exception as ex:  # timeout, connection, server error
            info.update(seconds=round(time.time() - t0, 2), error=f"{type(ex).__name__}: {ex}"[:300])
        return None, info


def figure_b64(c: dict, max_side: int) -> str:
    im = Image.open(os.path.join(ROOT, c["slide_path"])).convert("RGB")
    W, H = im.size
    x1, y1, x2, y2 = (int(c[k]) for k in ("bbox_x1", "bbox_y1", "bbox_x2", "bbox_y2"))
    p = 10  # pad 0.01 in 0-1000 units, same as scripts/vlm_regions.crop
    im = im.crop((int(max(0, x1 - p) * W / 1000), int(max(0, y1 - p) * H / 1000),
                  int(min(1000, x2 + p) * W / 1000), int(min(1000, y2 + p) * H / 1000)))
    if max(im.size) > max_side:
        im.thumbnail((max_side, max_side))
    buf = io.BytesIO()
    im.save(buf, format="JPEG", quality=90)
    return base64.b64encode(buf.getvalue()).decode()


def provenance(pc: dict, **extra) -> dict:
    return dict(status="prelabel_draft", is_gold=False, corrected_in="S06", annotator=pc["model"], method="vlm_prelabel",
                schema_version=SCHEMA_VERSION, prompt_version=PROMPT_VERSION,
                created_at=dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")) | extra


def process(c: dict, llm: LLM, pc: dict) -> dict:
    t = c["type"]
    t0 = time.time()
    rec = dict(crop_path=c["crop_path"], type=t, order=int(c["order"]), course_id=c["course_id"], source="prelabel")
    try:
        b64 = figure_b64(c, pc["max_image_side"])
    except Exception as ex:
        return rec | dict(decision="bad_crop", errors=[f"image: {ex}"], seconds=round(time.time() - t0, 2))
    s, si = llm.ask(SCREEN_SCHEMA, SCREEN_PROMPT, b64, pc["max_tokens"]["screen"])
    rec["calls"] = {"screen": si}
    if s is None:
        return rec | dict(decision="annotation_failed", errors=[f"screen: {si.get('error')}"], seconds=round(time.time() - t0, 2))
    rec["screen"] = s
    for cond, d in ((s["true_type"] == "not_figure", "not_figure"), (s["true_type"] != t, "misclassified"),
                    (not s["legible"], "blurry"), (not s["complete"], "bad_crop"), (s["too_simple"], "too_simple")):
        if cond:
            return rec | dict(decision=d, seconds=round(time.time() - t0, 2))
    schema, prompt = generation_schema(t), annotate_prompt(t)
    errs, ir = [], None
    for attempt in (0, 1):
        p = prompt if attempt == 0 else prompt + "\nA previous attempt had these errors, avoid them:\n- " + "\n- ".join(errs)
        a, ai = llm.ask(schema, p, b64, pc["max_tokens"]["annotate"])
        rec["calls"][f"annotate{attempt}"] = ai
        if a is None:
            errs = [ai.get("error", "no output")]
        else:
            ir = a | {"schema_version": SCHEMA_VERSION, "type": t}
            errs = validation_errors(ir)
        if not errs:
            break
        if attempt == 0:
            rec["first_errors"] = errs
    rec["retried"] = "first_errors" in rec
    rec["seconds"] = round(time.time() - t0, 2)
    if errs:
        return rec | dict(decision="annotation_failed", errors=errs)
    if too_simple(t, ir):
        return rec | dict(decision="too_simple", too_simple_rule=MIN_STRUCT[t], typeir=ir, provenance=provenance(pc))
    return rec | dict(decision="keep", typeir=ir, provenance=provenance(pc))


# ------------------------------------------------------------------------------------------------ helpers

class VramMonitor(threading.Thread):
    """polls nvidia-smi; peak / baseline memory.used in MiB"""

    def __init__(self, every: float = 0.5):
        super().__init__(daemon=True)
        self.every, self.samples, self.stop_flag = every, [], threading.Event()

    @staticmethod
    def read() -> tuple[int, int] | None:
        try:
            out = subprocess.run(["nvidia-smi", "--query-gpu=memory.used,memory.total", "--format=csv,noheader,nounits"],
                                 capture_output=True, text=True, timeout=5).stdout.split("\n")[0]
            used, total = (int(x) for x in out.split(","))
            return used, total
        except Exception:
            return None

    def run(self):
        while not self.stop_flag.is_set():
            r = self.read()
            if r:
                self.samples.append(r[0])
            time.sleep(self.every)

    def stop(self):
        self.stop_flag.set()
        self.join(timeout=5)
        return max(self.samples, default=None)


def ollama_ps(pc) -> list[dict]:
    import ollama
    try:
        return [dict(name=m.model, size_mib=m.size // 2 ** 20, vram_mib=m.size_vram // 2 ** 20)
                for m in ollama.Client(host=pc["base_url"]).ps().models]
    except Exception:
        return []


class Log:
    def __init__(self, path: str):
        self.path = path
        os.makedirs(os.path.dirname(path), exist_ok=True)
        self.records = {r["crop_path"]: r for r in st.read_jsonl(path)}

    def append(self, rec: dict):
        with open(self.path, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            f.flush()
            os.fsync(f.fileno())
        self.records[rec["crop_path"]] = rec


class Lock:
    def __init__(self, path):
        self.path = path

    def __enter__(self):
        if os.path.exists(self.path):
            pid = int(open(self.path).read().strip() or 0)
            try:
                os.kill(pid, 0)
                raise SystemExit(f"another prelabel run is active (pid {pid}, {self.path})")
            except ProcessLookupError:
                pass  # stale lock
        open(self.path, "w").write(str(os.getpid()))
        return self

    def __exit__(self, *a):
        if os.path.exists(self.path):
            os.remove(self.path)


def round_robin(rows: list[dict]) -> list[dict]:
    per = collections.defaultdict(list)
    for r in sorted(rows, key=lambda r: int(r["order"])):
        per[r["type"]].append(r)
    out, k = [], 0
    while any(per.values()):
        for t in list(per):
            if per[t]:
                out.append(per[t].pop(0))
        k += 1
    return out


def summarize(recs: list[dict]) -> dict:
    secs = [r["seconds"] for r in recs if "seconds" in r]
    ann = [r["calls"][k]["seconds"] for r in recs for k in r.get("calls", {}) if k.startswith("annotate")
           and "seconds" in r["calls"][k]]
    scr = [r["calls"]["screen"]["seconds"] for r in recs if "screen" in r.get("calls", {}) and "seconds" in r["calls"]["screen"]]
    dec = collections.Counter(r["decision"] for r in recs)
    trunc = sum(1 for r in recs for c in r.get("calls", {}).values() if c.get("done_reason") == "length")
    out = dict(n=len(recs), sec_per_figure_mean=round(statistics.mean(secs), 2) if secs else 0,
               sec_per_figure_median=round(statistics.median(secs), 2) if secs else 0,
               sec_per_figure_max=round(max(secs), 2) if secs else 0,
               sec_screen_mean=round(statistics.mean(scr), 2) if scr else 0,
               sec_annotate_call_mean=round(statistics.mean(ann), 2) if ann else 0,
               cut_at_max_tokens=trunc, retried=sum(bool(r.get("retried")) for r in recs))
    out.update({f"decision_{k}": v for k, v in dec.items()})
    return out


# ------------------------------------------------------------------------------------------------ commands

def cmd_import_legacy(cfg):
    pc = cfg["prelabel"]
    log = Log(resolve(cfg["testset"]["prelabel_log"]))
    ann = {}
    for line in open(resolve(pc["legacy"]["annotations"]), encoding="utf-8"):
        r = json.loads(line)
        ann[r["source"]["crop_path"]] = r
    n = collections.Counter()
    for line in open(resolve(pc["legacy"]["screen_log"]), encoding="utf-8"):
        old = json.loads(line)
        if old["crop_path"] in log.records:
            n["skipped_existing"] += 1
            continue
        rec = dict(crop_path=old["crop_path"], type=old["target_type"], order=old.get("order"), source="legacy_auto_testset",
                   screen=old.get("screen"), decision=old["decision"])
        a = ann.get(old["crop_path"])
        if old["decision"] == "keep":
            if a is None:
                rec["decision"], rec["errors"] = "annotation_failed", ["legacy keep without annotation"]
            else:
                ir = from_legacy(a["type"], a["typeir"])
                errs = validation_errors(ir)
                if errs:
                    rec["decision"], rec["errors"] = "annotation_failed", errs
                else:
                    p = a.get("provenance", {})
                    rec.update(typeir=ir, provenance=provenance(pc, annotator=p.get("annotator", pc["model"]),
                                                                method="legacy_auto_testset", prompt_version="auto_testset",
                                                                legacy_figure_id=a["figure_id"]))
        log.append(rec)
        n[rec["decision"]] += 1
    print(dict(n), "->", log.path)


def cmd_status(cfg):
    log = Log(resolve(cfg["testset"]["prelabel_log"]))
    c = collections.Counter((r["type"], r["decision"]) for r in log.records.values())
    types = sorted({t for t, _ in c})
    decs = [d for d, _ in REASONS]
    print(f"{'type':13s} " + " ".join(f"{d[:10]:>10s}" for d in decs))
    for t in types:
        print(f"{t:13s} " + " ".join(f"{c[(t, d)]:10d}" for d in decs))
    new = [r for r in log.records.values() if r.get("source") == "prelabel"]
    print("prelabel records:", len(new), summarize(new) if new else "")
    lock = resolve(cfg["prelabel"]["lock"])
    print("running:", open(lock).read().strip() if os.path.exists(lock) else "no")


def cmd_trial(cfg, n: int):
    pc = cfg["prelabel"]
    log = Log(resolve(cfg["testset"]["prelabel_log"]))
    _, queue, _, _ = st.allocate(cfg, log.records)
    todo = [c for c in round_robin(queue) if c["crop_path"] not in log.records][:n]
    base = VramMonitor.read()
    mon = VramMonitor()
    llm = LLM(pc)
    with Lock(resolve(pc["lock"])), start_run("prelabel_trial", cfg) as tr:
        mon.start()
        recs = []
        for i, c in enumerate(todo, 1):
            rec = process(c, llm, pc)
            log.append(rec)
            recs.append(rec)
            print(f"[{i}/{len(todo)}] {c['type']:12s} {rec['decision']:17s} {rec.get('seconds', 0):6.1f}s", flush=True)
        peak = mon.stop()
        m = summarize(recs) | dict(vram_baseline_mib=base[0] if base else None, vram_total_mib=base[1] if base else None,
                                   vram_peak_mib=peak, vram_model_mib=(peak - base[0]) if base and peak else None)
        ps = ollama_ps(pc)
        if ps:
            m["ollama_size_vram_mib"] = ps[0]["vram_mib"]
            m["ollama_size_mib"] = ps[0]["size_mib"]
        m["est_hours_per_1000"] = round(m["sec_per_figure_mean"] * 1000 / 3600, 2)
        tr.log_metrics(m, step=len(recs))
        json.dump(dict(metrics=m, per_type=collections.Counter(r["type"] for r in recs), records=[
            {k: r.get(k) for k in ("crop_path", "type", "decision", "seconds", "calls", "errors")} for r in recs]),
            open(os.path.join(tr.dir or ".", "trial_records.json"), "w"), ensure_ascii=False, indent=1)
    print(json.dumps(m, indent=1))


def cmd_run(cfg):
    pc = cfg["prelabel"]
    log = Log(resolve(cfg["testset"]["prelabel_log"]))
    llm = LLM(pc)
    stop = {"flag": False}

    def _sig(*_):
        stop["flag"] = True
        print("stop requested: finishing the current figure", flush=True)
    signal.signal(signal.SIGTERM, _sig)
    signal.signal(signal.SIGINT, _sig)
    with Lock(resolve(pc["lock"])), start_run("prelabel_run", cfg) as tr:
        done = 0
        t_start = time.time()
        recent = []
        for rnd in range(1, pc["max_rounds"] + 1):
            sel, queue, report, course_n = st.allocate(cfg, log.records)
            st.write_outputs(cfg, sel, queue, report, course_n, log.records)
            todo = [c for c in round_robin(queue) if c["crop_path"] not in log.records]
            tr.log_metrics(dict(round=rnd, selected=len(sel), queue_todo=len(todo),
                                complete_types=sum(r["complete"] for r in report.values())), step=done)
            print(f"round {rnd}: selected {len(sel)}, queue {len(todo)}", flush=True)
            if not todo or stop["flag"]:
                break
            for c in todo:
                if stop["flag"]:
                    break
                rec = process(c, llm, pc)
                log.append(rec)
                recent.append(rec)
                done += 1
                if done % pc["metrics_every"] == 0:
                    m = summarize(recent) | dict(done=done, elapsed_h=round((time.time() - t_start) / 3600, 2),
                                                 vram_used_mib=(VramMonitor.read() or [None])[0])
                    tr.log_metrics(m, step=done)
                    print(f"{done} done, {m['sec_per_figure_mean']}s/fig, {dict(collections.Counter(r['decision'] for r in recent))}",
                          flush=True)
                    recent = []
            if stop["flag"]:
                break
        sel, queue, report, course_n = st.allocate(cfg, log.records)
        out, m = st.write_outputs(cfg, sel, queue, report, course_n, log.records)
        tr.log_metrics(m | dict(done=done, complete_types=sum(r["complete"] for r in report.values())), step=done)
        tr.log_artifact(os.path.join(out, "allocation.md"))
    print(open(os.path.join(out, "allocation.md"), encoding="utf-8").read())


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("cmd", choices=["import-legacy", "trial", "run", "status"])
    ap.add_argument("--config", default="configs/prelabel.yaml")
    ap.add_argument("--set", action="append", default=[])
    ap.add_argument("--n", type=int, default=None, help="trial size (default prelabel.trial_n)")
    a = ap.parse_args()
    cfg = load_config(a.config, a.set)
    set_seed(int(cfg["seed"]))
    {"import-legacy": cmd_import_legacy, "status": cmd_status, "run": cmd_run,
     "trial": lambda c: cmd_trial(c, a.n or c["prelabel"]["trial_n"])}[a.cmd](cfg)


if __name__ == "__main__":
    sys.exit(main())
