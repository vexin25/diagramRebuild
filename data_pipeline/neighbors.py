"""S04.1 page neighbour index: page_id -> (prev_id, next_id, chunk_id).

Pages of a course are ordered by the slide files that actually exist in images/final_images (page numbers skip in
about a quarter of the courses), so prev/next are the nearest existing pages, not page_number +/- 1.
chunk_id is the segment_id (from index/segments.jsonl) that holds the page; every page belongs to exactly one.

Output: index/pages/neighbors.csv with page_id, course_id, page_no, rank, prev_id, next_id, chunk_id, slide_path,
gap_before (missing page numbers between prev and this page). Library use: load_neighbors(), neighbours_of().

  .venv/bin/python -m data_pipeline.neighbors [--config configs/ocr.yaml]
"""
from __future__ import annotations

import argparse
import collections
import csv
import json
import os

from src.common.config import load_config, resolve
from src.common.tracking import start_run

COLS = ["page_id", "course_id", "page_no", "rank", "prev_id", "next_id", "chunk_id", "slide_path", "gap_before"]


def page_id_of(path: str) -> str:
    return os.path.splitext(os.path.basename(path))[0]


def build(image_dir: str, segments_path: str) -> list[dict]:
    chunk = {}
    with open(segments_path, encoding="utf-8") as f:
        for line in f:
            s = json.loads(line)
            for p in s["slide_paths"]:
                chunk[page_id_of(p)] = s["segment_id"]
    courses = collections.defaultdict(list)
    for name in os.listdir(image_dir):
        pid = page_id_of(name)
        c, n = pid.rsplit("_", 1)
        courses[c].append((int(n), pid, name))
    rel_dir = os.path.relpath(image_dir, resolve(".")).replace(os.sep, "/")
    rows = []
    for c in sorted(courses, key=lambda x: (len(x), x)):
        pages = sorted(courses[c])
        for i, (n, pid, name) in enumerate(pages):
            prev, nxt = (pages[i - 1] if i else None), (pages[i + 1] if i + 1 < len(pages) else None)
            rows.append(dict(page_id=pid, course_id=c, page_no=n, rank=i, prev_id=prev[1] if prev else "",
                             next_id=nxt[1] if nxt else "", chunk_id=chunk.get(pid, ""),
                             slide_path=f"{rel_dir}/{name}", gap_before=(n - prev[0] - 1) if prev else 0))
    return rows


def load_neighbors(path: str | None = None) -> dict[str, dict]:
    path = path or resolve("index/pages/neighbors.csv")
    with open(path, encoding="utf-8") as f:
        return {r["page_id"]: r for r in csv.DictReader(f)}


def neighbours_of(nb: dict[str, dict], page_id: str, k: int = 1) -> list[str]:
    """page_id plus up to k existing pages before and after it, in course order"""
    out, cur = [page_id], page_id
    for _ in range(k):
        cur = nb[cur]["prev_id"] if cur else ""
        if cur:
            out.insert(0, cur)
    cur = page_id
    for _ in range(k):
        cur = nb[cur]["next_id"] if cur else ""
        if cur:
            out.append(cur)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--config", default="configs/ocr.yaml")
    ap.add_argument("--set", action="append", default=[])
    a = ap.parse_args()
    cfg = load_config(a.config, a.set)
    nc = cfg["neighbors"]
    with start_run("neighbors", cfg) as tr:
        rows = build(resolve(nc["image_dir"]), resolve(nc["segments"]))
        out = resolve(nc["out"])
        os.makedirs(os.path.dirname(out), exist_ok=True)
        with open(out, "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, COLS)
            w.writeheader()
            w.writerows(rows)
        by_c = collections.defaultdict(list)
        for r in rows:
            by_c[r["course_id"]].append(r["gap_before"])
        m = dict(pages=len(rows), courses=len(by_c), no_chunk=sum(1 for r in rows if not r["chunk_id"]),
                 courses_with_gaps=sum(1 for g in by_c.values() if any(g)),
                 pages_after_gap=sum(1 for r in rows if r["gap_before"]))
        m["courses_with_gaps_ratio"] = round(m["courses_with_gaps"] / m["courses"], 4)
        m["pages_after_gap_ratio"] = round(m["pages_after_gap"] / m["pages"], 4)
        tr.log_metrics(m)
    print(out, m)


if __name__ == "__main__":
    main()
