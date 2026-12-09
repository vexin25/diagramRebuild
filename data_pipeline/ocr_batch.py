"""S04.2 OCR batch: PaddleOCR (PP-OCRv5, GPU) over a page list, one JSON per page, resumable.

Runs in .venv-ocr (Python 3.13; PaddlePaddle has no 3.14 wheel):
  .venv-ocr/bin/python -m data_pipeline.ocr_batch build-list [--list testset]   # page list -> index/ocr/<list>_pages.txt
  .venv-ocr/bin/python -m data_pipeline.ocr_batch trial [--n 30]                # speed + GPU memory check
  .venv-ocr/bin/python -m data_pipeline.ocr_batch run [--list testset]          # background job
  .venv-ocr/bin/python -m data_pipeline.ocr_batch status [--list testset]

Page list "testset": every slide page of the selected test-set figures plus up to neighbors_k existing pages before
and after it in the same course (index/pages/neighbors.csv, data_pipeline.neighbors; page numbers skip, so these
are the nearest pages that exist, not page_no +/- 1).

Per page: ocr/pages/<course_id>/<page_id>.json with
  page_id, course_id, chunk_id, slide_path, width, height, engine, seconds,
  lines: [{text, conf, bbox [x1,y1,x2,y2] px, bbox_0_1000, poly [[x,y]x4] px}] in reading order (top->bottom, left->right),
  text: the lines joined by newline.
Resume: a page is done when its JSON exists (written to .tmp then renamed, so a killed run never leaves half a file).
Failures: retried max_retries times in the run; still failing pages go to index/ocr/failures.jsonl and are
tried again on the next run. A lock file prevents two runs at once; SIGTERM/SIGINT finish the current batch.
Run records: runs/<time>_ocr_<cmd>/ through log_metrics().
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import signal
import subprocess
import time

from data_pipeline.neighbors import load_neighbors, neighbours_of
from src.common.config import load_config, resolve
from src.common.lock import Lock
from src.common.tracking import start_run

ENGINE_VERSION = "ocr-1"  # bump when the engine settings or the JSON layout change
STOP = False


def _sig(*_):
    global STOP
    STOP = True
    print("stop requested: finishing the current batch", flush=True)


# ---------------------------------------------------------------- page lists
def build_list(cfg, name: str) -> tuple[list[str], dict]:
    spec = cfg["ocr"]["lists"][name]
    nb = load_neighbors(resolve(cfg["neighbors"]["out"]))
    rows = [r for r in csv.DictReader(open(resolve(spec["manifest"]), encoding="utf-8-sig")) if r["status"] == "selected"]
    centre = sorted({os.path.splitext(os.path.basename(r["slide_path"]))[0] for r in rows})
    missing = [p for p in centre if p not in nb]
    pages, seen = [], set()
    for p in centre:
        for q in (neighbours_of(nb, p, int(spec["neighbors_k"])) if p in nb else [p]):
            if q not in seen:
                seen.add(q)
                pages.append(q)
    info = dict(list=name, figures=len(rows), centre_pages=len(centre), pages=len(pages),
                neighbour_pages=len(pages) - len(centre), centre_missing_in_index=len(missing),
                no_prev=sum(1 for p in centre if p in nb and not nb[p]["prev_id"]),
                no_next=sum(1 for p in centre if p in nb and not nb[p]["next_id"]))
    return pages, info


def list_path(cfg, name):
    return os.path.join(resolve(cfg["ocr"]["list_dir"]), f"{name}_pages.txt")


def read_list(cfg, name) -> list[str]:
    p = list_path(cfg, name)
    if not os.path.exists(p):
        raise SystemExit(f"no page list {p}: run build-list --list {name} first")
    return [x.strip() for x in open(p, encoding="utf-8") if x.strip()]


def out_path(cfg, pid: str) -> str:
    return os.path.join(resolve(cfg["ocr"]["out_dir"]), pid.rsplit("_", 1)[0], f"{pid}.json")


def done(cfg, pid: str) -> bool:
    return os.path.exists(out_path(cfg, pid))


# ---------------------------------------------------------------- engine
def make_engine(cfg):
    import ctypes
    for lib in cfg["ocr"].get("preload_libs") or []:  # e.g. libgomp.so.1 when the system has none (no sudo for apt)
        if os.path.exists(resolve(lib)):
            ctypes.CDLL(resolve(lib), mode=ctypes.RTLD_GLOBAL)
    from paddleocr import PaddleOCR  # imported here: build-list/status work without paddle
    e = dict(cfg["ocr"]["engine"])
    return PaddleOCR(**e)


def gpu_mem_mib() -> int | None:
    try:
        out = subprocess.run(["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"],
                             capture_output=True, text=True, timeout=10).stdout
        return int(out.split()[0])
    except Exception:
        return None


def to_record(res, nbrow: dict, cfg, seconds: float) -> dict:
    j = res.json["res"] if hasattr(res, "json") and "res" in res.json else res
    texts, scores = list(j.get("rec_texts", [])), [float(s) for s in j.get("rec_scores", [])]
    polys = [[[int(round(x)), int(round(y))] for x, y in p] for p in j.get("rec_polys", [])]
    boxes = [[int(round(v)) for v in b] for b in j.get("rec_boxes", [])] or \
            [[min(x for x, _ in p), min(y for _, y in p), max(x for x, _ in p), max(y for _, y in p)] for p in polys]
    from PIL import Image
    with Image.open(resolve(nbrow["slide_path"])) as im:
        W, H = im.size
    lo = float(cfg["ocr"].get("min_conf", 0))
    lines = []
    for t, s, b, p in zip(texts, scores, boxes, polys):
        if not t.strip():
            continue
        ln = dict(text=t, conf=round(s, 4), bbox=b, bbox_0_1000=[round(b[0] * 1000 / W), round(b[1] * 1000 / H),
                                                                  round(b[2] * 1000 / W), round(b[3] * 1000 / H)], poly=p)
        if s < lo:
            ln["low_conf"] = True
        lines.append(ln)
    # reading order: rows by vertical centre (half a line height tolerance), then left to right
    lines.sort(key=lambda l: (l["bbox"][1] + l["bbox"][3]) / 2)
    rows_, cur = [], []
    for l in lines:
        h = max(1, l["bbox"][3] - l["bbox"][1])
        if cur and (l["bbox"][1] + l["bbox"][3]) / 2 - (cur[-1]["bbox"][1] + cur[-1]["bbox"][3]) / 2 > h / 2:
            rows_.append(cur)
            cur = []
        cur.append(l)
    if cur:
        rows_.append(cur)
    lines = [l for r in rows_ for l in sorted(r, key=lambda l: l["bbox"][0])]
    return dict(page_id=nbrow["page_id"], course_id=nbrow["course_id"], chunk_id=nbrow["chunk_id"],
                slide_path=nbrow["slide_path"], width=W, height=H,
                engine=dict(version=ENGINE_VERSION, **cfg["ocr"]["engine"]), seconds=round(seconds, 3),
                n_lines=len(lines), mean_conf=round(sum(l["conf"] for l in lines) / len(lines), 4) if lines else None,
                lines=lines, text="\n".join(l["text"] for l in lines))


def write_atomic(path: str, rec: dict):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(rec, f, ensure_ascii=False)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def ocr_pages(engine, cfg, nb, pids: list[str]) -> tuple[list[dict], list[tuple[str, str]]]:
    """OCR a batch; on a batch error fall back to one page at a time so one bad page does not sink the rest"""
    paths = [resolve(nb[p]["slide_path"]) for p in pids]
    t0 = time.time()
    try:
        res = list(engine.predict(paths))
        dt = (time.time() - t0) / max(1, len(pids))
        return [to_record(r, nb[p], cfg, dt) for p, r in zip(pids, res)], []
    except Exception as ex:
        if len(pids) == 1:
            return [], [(pids[0], f"{type(ex).__name__}: {ex}"[:300])]
    ok, bad = [], []
    for p in pids:
        o, b = ocr_pages(engine, cfg, nb, [p])
        ok += o
        bad += b
    return ok, bad


def process(cfg, name: str, todo: list[str], tr, label: str) -> dict:
    oc = cfg["ocr"]
    nb = load_neighbors(resolve(cfg["neighbors"]["out"]))
    m0 = gpu_mem_mib()
    t_load = time.time()
    engine = make_engine(cfg)
    t_load = time.time() - t_load
    n_ok = n_fail = 0
    secs, lines_n, confs, peak = [], [], [], m0 or 0
    tries = {p: 0 for p in todo}
    queue = list(todo)
    t_start = time.time()
    fails = open(resolve(oc["failures"]), "a", encoding="utf-8")
    while queue and not STOP:
        batch, queue = queue[:int(oc["batch_pages"])], queue[int(oc["batch_pages"]):]
        ok, bad = ocr_pages(engine, cfg, nb, batch)
        for rec in ok:
            write_atomic(out_path(cfg, rec["page_id"]), rec)
            n_ok += 1
            secs.append(rec["seconds"])
            lines_n.append(rec["n_lines"])
            if rec["mean_conf"] is not None:
                confs.append(rec["mean_conf"])
        for p, err in bad:
            tries[p] += 1
            if tries[p] <= int(oc["max_retries"]):
                queue.append(p)
            else:
                n_fail += 1
                fails.write(json.dumps(dict(page_id=p, list=name, error=err, attempts=tries[p],
                                            time=time.strftime("%Y-%m-%dT%H:%M:%S")), ensure_ascii=False) + "\n")
                fails.flush()
        g = gpu_mem_mib()
        peak = max(peak, g or 0)
        done_n = n_ok + n_fail
        if done_n and (done_n % int(oc["metrics_every"]) < int(oc["batch_pages"]) or not queue):
            el = time.time() - t_start
            m = dict(pages_done=n_ok, pages_failed=n_fail, sec_per_page=round(el / max(1, n_ok), 3),
                     gpu_mem_peak_mib=peak, mean_lines=round(sum(lines_n) / max(1, len(lines_n)), 1))
            tr.log_metrics(m, step=done_n)
            left = len(queue)
            print(f"[{label}] {n_ok} ok, {n_fail} failed, {m['sec_per_page']} s/page, "
                  f"left {left} (~{left * m['sec_per_page'] / 60:.1f} min), GPU peak {peak} MiB", flush=True)
    fails.close()
    el = time.time() - t_start
    s = sorted(secs)
    return dict(pages=len(todo), ok=n_ok, failed=n_fail, stopped_early=STOP and bool(queue), left=len(queue),
                model_load_s=round(t_load, 1), wall_s=round(el, 1), sec_per_page=round(el / max(1, n_ok), 3),
                sec_per_page_median=s[len(s) // 2] if s else None, gpu_mem_before_mib=m0, gpu_mem_peak_mib=peak,
                mean_lines=round(sum(lines_n) / max(1, len(lines_n)), 1),
                mean_conf=round(sum(confs) / max(1, len(confs)), 4) if confs else None,
                empty_pages=sum(1 for x in lines_n if x == 0))


# ---------------------------------------------------------------- commands
def cmd_build_list(cfg, a):
    pages, info = build_list(cfg, a.list)
    p = list_path(cfg, a.list)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, "w", encoding="utf-8").write("\n".join(pages) + "\n")
    json.dump(info, open(p.replace("_pages.txt", "_list.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(p, info)


def cmd_trial(cfg, a):
    pages = read_list(cfg, a.list)
    todo = [p for p in pages if not done(cfg, p)][:a.n or int(cfg["ocr"]["trial_n"])]
    with Lock(resolve(cfg["ocr"]["lock"])), start_run("ocr_trial", cfg) as tr:
        r = process(cfg, a.list, todo, tr, "trial")
        tr.log_metrics({f"trial_{k}": v for k, v in r.items() if isinstance(v, (int, float)) and v is not None})
    print(json.dumps(r, indent=1))


def cmd_run(cfg, a):
    signal.signal(signal.SIGTERM, _sig)
    signal.signal(signal.SIGINT, _sig)
    pages = read_list(cfg, a.list)
    todo = [p for p in pages if not done(cfg, p)]
    print(f"list {a.list}: {len(pages)} pages, {len(pages) - len(todo)} already done, {len(todo)} to do", flush=True)
    if not todo:
        return
    with Lock(resolve(cfg["ocr"]["lock"])), start_run(f"ocr_run_{a.list}", cfg) as tr:
        r = process(cfg, a.list, todo, tr, "run")
        tr.log_metrics({k: v for k, v in r.items() if isinstance(v, (int, float)) and v is not None})
    print(json.dumps(r, indent=1))
    cmd_status(cfg, a)


def cmd_status(cfg, a):
    pages = read_list(cfg, a.list)
    d = [p for p in pages if done(cfg, p)]
    fp = resolve(cfg["ocr"]["failures"])
    failed = {}
    if os.path.exists(fp):
        for l in open(fp, encoding="utf-8"):
            r = json.loads(l)
            failed[r["page_id"]] = r["error"]
    open_fail = {p: e for p, e in failed.items() if p in set(pages) and not done(cfg, p)}
    lk = resolve(cfg["ocr"]["lock"])
    print(f"list {a.list}: {len(d)}/{len(pages)} pages done, {len(open_fail)} failed and not yet redone, "
          f"running: {open(lk).read().strip() if os.path.exists(lk) else 'no'}")
    for p, e in list(open_fail.items())[:10]:
        print(" ", p, e)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("cmd", choices=["build-list", "trial", "run", "status"])
    ap.add_argument("--config", default="configs/ocr.yaml")
    ap.add_argument("--set", action="append", default=[])
    ap.add_argument("--list", default="testset")
    ap.add_argument("--n", type=int, default=0)
    a = ap.parse_args()
    cfg = load_config(a.config, a.set)
    os.makedirs(resolve(cfg["ocr"]["list_dir"]), exist_ok=True)
    dict(build_list=cmd_build_list, trial=cmd_trial, run=cmd_run, status=cmd_status)[a.cmd.replace("-", "_")](cfg, a)


if __name__ == "__main__":
    main()
