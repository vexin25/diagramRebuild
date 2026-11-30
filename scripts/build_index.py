"""Step 1: build the index table from the LecSlides-370K summary + qa JSON files.

Output (in ./index/):
  segments.jsonl   one row per segment (QA kept as a nested list)
  index.csv        one row per QA pair (long format); a segment with no QA gets one row with empty QA fields
  courses.jsonl    one row per course: split(s), segment list, all summaries concatenated (input for step 2)

Columns: split, course_id, segment_id, slide_paths, n_slides, summary,
         qa_idx, qa_type, question, answer, explain, answer_length
Notes:
  - segment_id = <course_id>_<first page>-<last page>, e.g. 25007_007-010 (verified unique across all splits)
  - JSON paths "images/X.jpg" are rewritten to the on-disk "images/final_images/X.jpg"
  - train QA has no `type` field -> qa_type is empty for train
  - some val/test QA segments have no summary -> summary is empty (outer join)
"""
import csv, json, os, collections

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "index")
IMG_DIR = "images/final_images"
SPLITS = ["train", "val", "test"]


def parse_name(p):
    stem = os.path.splitext(os.path.basename(p))[0]
    course, page = stem.split("_")
    return course, page


def seg_key(images):
    course, first = parse_name(images[0])
    _, last = parse_name(images[-1])
    assert all(parse_name(p)[0] == course for p in images), images
    return course, f"{course}_{first}-{last}"


def main():
    os.makedirs(OUT, exist_ok=True)
    segs = {}  # (split, segment_id) -> row
    for split in SPLITS:
        def get(images):
            course, sid = seg_key(images)
            k = (split, sid)
            if k not in segs:
                segs[k] = dict(split=split, course_id=course, segment_id=sid,
                               slide_paths=[f"{IMG_DIR}/{os.path.basename(p)}" for p in images],
                               summary="", qa=[])
            return segs[k]

        for r in json.load(open(os.path.join(ROOT, f"LecSlides-370K_summary_{split}.json"))):
            get(r["image"])["summary"] = r["summary"]
        for r in json.load(open(os.path.join(ROOT, f"LecSlides-370K_qa_{split}.json"))):
            qs = r["qa_pair"] if isinstance(r["qa_pair"], list) else [r["qa_pair"]]
            row = get(r["image"])
            for q in qs:
                row["qa"].append(dict(type=q.get("type", ""), question=q["question"], answer=q["answer"],
                                      explain=q["explain"], answer_length=q.get("answer_length")))

    ids = collections.Counter(sid for _, sid in segs)
    dup = [s for s, n in ids.items() if n > 1]
    print("segment_id duplicated across splits:", len(dup), dup[:5])

    rows = sorted(segs.values(), key=lambda r: (SPLITS.index(r["split"]), r["segment_id"]))
    with open(os.path.join(OUT, "segments.jsonl"), "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    cols = ["split", "course_id", "segment_id", "slide_paths", "n_slides", "summary",
            "qa_idx", "qa_type", "question", "answer", "explain", "answer_length"]
    n_csv = 0
    with open(os.path.join(OUT, "index.csv"), "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(cols)
        for r in rows:
            base = [r["split"], r["course_id"], r["segment_id"], ";".join(r["slide_paths"]),
                    len(r["slide_paths"]), r["summary"]]
            for i, q in enumerate(r["qa"] or [None]):
                qa = ["", "", "", "", "", ""] if q is None else \
                     [i, q["type"], q["question"], q["answer"], q["explain"], q["answer_length"]]
                w.writerow(base + qa)
                n_csv += 1

    # course-level aggregation for step 2 (a course may appear in several splits; merge by course_id)
    courses = collections.OrderedDict()
    for r in sorted(rows, key=lambda r: r["segment_id"]):
        c = courses.setdefault(r["course_id"], dict(course_id=r["course_id"], splits=set(), segment_ids=[], summaries=[]))
        c["splits"].add(r["split"])
        c["segment_ids"].append(r["segment_id"])
        if r["summary"]:
            c["summaries"].append(r["summary"])
    with open(os.path.join(OUT, "courses.jsonl"), "w", encoding="utf-8") as f:
        for c in courses.values():
            c["splits"] = sorted(c["splits"])
            c["n_segments"] = len(c["segment_ids"])
            c["concat_summary"] = "\n".join(c.pop("summaries"))
            f.write(json.dumps(c, ensure_ascii=False) + "\n")

    by_split = collections.Counter(r["split"] for r in rows)
    print("segments:", dict(by_split), "total", len(rows))
    print("segments without summary:", sum(not r["summary"] for r in rows),
          "| without QA:", sum(not r["qa"] for r in rows))
    print("csv rows (one per QA pair):", n_csv)
    print("courses:", len(courses), "| courses with no summary at all:",
          sum(not c["concat_summary"] for c in courses.values()))
    lens = sorted(len(c["concat_summary"]) for c in courses.values())
    print("concat summary chars: median", lens[len(lens) // 2], "p95", lens[int(len(lens) * .95)], "max", lens[-1])


if __name__ == "__main__":
    main()
