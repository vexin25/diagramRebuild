"""Step 3: find segments whose slides contain figures (charts / diagrams / tables / maps), then count per domain.

The dataset has no figure/OCR field, so detection is text-based: regexes over each segment's summary and its
QA question+explain text (both were written by the dataset authors' model while looking at the slide images),
plus QA type 'image' / 'table' where present (val/test only).

Output (index/):
  figure_segments.csv   one row per segment: ids, domain, has_figure, figure_types, matched phrases, slide paths
  figure_stats.csv      per domain: courses, segments, segments with figure, ratio, per-type counts
has_figure = chart | diagram | table | map. 'image' (photo / screenshot / picture) is tagged but not counted.
Domains come from index/course_domains_ollama.jsonl (step 2); courses not yet classified show as "(unclassified)".
"""
import csv, json, os, re, collections

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IDX = os.path.join(ROOT, "index")

PATTERNS = {
    "chart": r"\b(?:bar|pie|line|flow|org(?:anizational)?|gantt|area|radar|column|donut|doughnut|stacked)?[ -]?charts?\b"
             r"|\bgraphs?\b|\bhistograms?\b|\bscatter ?plots?\b|\b(?:box|line|dot) plots?\b|\bplotted\b"
             r"|\b[xy][ -]axis\b|\b(?:vertical|horizontal) axis\b|\binfographics?\b",
    "diagram": r"\bdiagrams?\b|\bdiagrammatic\b|\bschematics?\b|\bflow ?charts?\b|\bvenn\b|\b(?:mind|concept) maps?\b"
               r"|\btimelines?\b|\bprocess flow\b|\bflow diagram\b|\bpyramid diagram\b|\bcycle diagram\b|\btree diagram\b",
    "table": r"\btables?\b(?! of contents)|\btabular\b|\bperiodic table\b|\bspreadsheets?\b",
    "map": r"\bmaps?\b(?! out)(?!ped)",
    "image": r"\bphotos?\b|\bphotographs?\b|\bscreenshots?\b|\bpictures?\b|\bimages? of\b|\bdepict(?:s|ed|ing)? an? (?:image|photo)\b",
}
RX = {k: re.compile(v, re.I) for k, v in PATTERNS.items()}
FIGURE_TYPES = ["chart", "diagram", "table", "map"]
# 'mind map'/'concept map' are diagrams, not geographic maps
MAP_EXCLUDE = re.compile(r"\b(?:mind|concept|road|site|heat|journey|story|strategy|process) maps?\b", re.I)


def detect(text):
    types, hits = set(), []
    for t, rx in RX.items():
        for m in rx.finditer(text):
            s = m.group(0).strip()
            if t == "map" and MAP_EXCLUDE.search(text[max(0, m.start() - 12):m.end()]):
                continue
            types.add(t); hits.append(s.lower())
    return types, hits


def load_domains():
    p = os.path.join(IDX, "course_domains_ollama.jsonl")
    d = {}
    if os.path.exists(p):
        for l in open(p, encoding="utf-8"):
            r = json.loads(l)
            if r["domain"]:
                d[r["course_id"]] = r["domain"]
    auth = os.path.join(IDX, "author_domains.csv")
    if os.path.exists(auth):
        for row in csv.DictReader(open(auth, encoding="utf-8")):
            d[row["course_id"]] = row["domain"]
    return d


def main():
    dom = load_domains()
    stats = collections.defaultdict(lambda: collections.Counter())
    courses = collections.defaultdict(set)
    n = nf = 0
    with open(os.path.join(IDX, "figure_segments.csv"), "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["split", "course_id", "segment_id", "domain", "has_figure", "figure_types", "evidence",
                    "qa_types", "n_slides", "slide_paths"])
        for l in open(os.path.join(IDX, "segments.jsonl"), encoding="utf-8"):
            r = json.loads(l)
            text = r["summary"] + "\n" + "\n".join(q["question"] + " " + q["explain"] for q in r["qa"])
            types, hits = detect(text)
            qa_types = sorted({q["type"] for q in r["qa"] if q["type"]})
            if "table" in qa_types: types.add("table"); hits.append("qa_type:table")
            if "image" in qa_types: types.add("image"); hits.append("qa_type:image")
            has = bool(types & set(FIGURE_TYPES))
            d = dom.get(r["course_id"], "(unclassified)")
            n += 1; nf += has
            courses[d].add(r["course_id"])
            s = stats[d]; s["segments"] += 1; s["with_figure"] += has
            for t in types: s[t] += 1
            ev = "; ".join(f"{k}×{v}" for k, v in collections.Counter(hits).most_common(6))
            w.writerow([r["split"], r["course_id"], r["segment_id"], d, int(has),
                        "|".join(t for t in PATTERNS if t in types), ev, "|".join(qa_types),
                        len(r["slide_paths"]), ";".join(r["slide_paths"])])

    cols = ["courses", "segments", "with_figure", "ratio"] + list(PATTERNS)
    rows = sorted(stats.items(), key=lambda kv: (kv[0] == "(unclassified)", -kv[1]["with_figure"]))
    with open(os.path.join(IDX, "figure_stats.csv"), "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f); w.writerow(["domain"] + cols)
        tot = collections.Counter()
        for d, s in rows:
            vals = [len(courses[d]), s["segments"], s["with_figure"], f"{s['with_figure']/s['segments']:.3f}"] + [s[t] for t in PATTERNS]
            w.writerow([d] + vals)
            tot.update(s)
        w.writerow(["TOTAL", sum(len(v) for v in courses.values()), tot["segments"], tot["with_figure"],
                    f"{tot['with_figure']/tot['segments']:.3f}"] + [tot[t] for t in PATTERNS])
    print(f"segments {n}, with figure {nf} ({nf/n:.1%}); classified courses {len(dom)}")
    print(f"{'domain':44s} {'crs':>6s} {'segs':>7s} {'fig':>7s} {'ratio':>6s} " + " ".join(f"{t:>7s}" for t in PATTERNS))
    for d, s in rows:
        print(f"{d:44s} {len(courses[d]):6d} {s['segments']:7d} {s['with_figure']:7d} {s['with_figure']/s['segments']:6.1%} "
              + " ".join(f"{s[t]:7d}" for t in PATTERNS))


if __name__ == "__main__":
    main()
