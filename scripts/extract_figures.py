"""Step 4: crop figure regions from the target domain's candidate slides and classify them with the local VLM.

Candidates: segments with has_figure=1 in index/figure_segments.csv (step 3) whose course domain is the target.
Per slide:
  1. detect   - qwen3.8:27b lists every visual element with bbox (0-1000) + category (vlm_regions.analyze)
  2. filter   - drop excluded categories (web/software screenshot, photo, decorative, logo/icon, code/text)
                and regions < MIN_AREA of the slide
  3. verify   - re-classify each remaining crop on its own (vlm_regions.verify); keep only if still a KEEP category
  4. save     - crops/<domain_slug>/<category>/<slide>_r<i>.png
Records : index/figures_<slug>.jsonl  (one line per slide, all regions incl. excluded ones; resumable)
Summary : --report  -> index/figures_<slug>_regions.csv + counts per category

Usage:
  .venv/bin/python scripts/extract_figures.py --limit 30          # quick check
  .venv/bin/python scripts/extract_figures.py                     # all candidate slides (resumes)
  .venv/bin/python scripts/extract_figures.py --report
"""
import argparse, collections, csv, json, os, random, re, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vlm_regions import KEEP, EXCLUDE, analyze, crop, make_model, make_verifier, verify  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IDX = os.path.join(ROOT, "index")
MIN_AREA = 0.01  # fraction of slide area (bbox units are 0-1000 -> 1e6 total)


def slug(s):
    return re.sub(r"[^a-z0-9]+", "_", s.lower()).strip("_")


def candidates(domain):
    segs = [r for r in csv.DictReader(open(os.path.join(IDX, "figure_segments.csv"), encoding="utf-8-sig"))
            if r["domain"] == domain and r["has_figure"] == "1"]
    random.Random(0).shuffle(segs)  # random order -> partial runs are a representative sample
    for r in segs:
        for p in r["slide_paths"].split(";"):
            yield r, p


def process(model, model_v, seg, path, crop_dir):
    slide = os.path.splitext(os.path.basename(path))[0]
    regions = analyze(model, os.path.join(ROOT, path))
    for i, g in enumerate(regions):
        x1, y1, x2, y2 = g["bbox"]
        area = (x2 - x1) * (y2 - y1) / 1e6
        g["area"] = round(area, 4)
        g["verify_category"] = g["verify_reason"] = g["crop_path"] = ""
        if not g["keep"]:
            g["status"] = "excluded:" + g["category"]
        elif area < MIN_AREA:
            g["keep"], g["status"] = False, "excluded:too_small"
        else:
            img = crop(os.path.join(ROOT, path), g["bbox"])
            vc, why = verify(model_v, img)
            g["verify_category"], g["verify_reason"] = vc, why
            if vc in KEEP:
                g["category"] = vc  # crop-level label is the final type
                d = os.path.join(crop_dir, vc); os.makedirs(d, exist_ok=True)
                out = os.path.join(d, f"{slide}_r{i}.png"); img.save(out)
                g["crop_path"] = os.path.relpath(out, ROOT); g["status"] = "kept"
            else:
                g["keep"], g["status"] = False, "excluded_by_verify:" + vc
    return dict(slide=slide, slide_path=path, segment_id=seg["segment_id"], course_id=seg["course_id"],
                split=seg["split"], regions=regions)


def run(domain, limit):
    s = slug(domain)
    out_path = os.path.join(IDX, f"figures_{s}.jsonl")
    crop_dir = os.path.join(ROOT, "crops", s)
    done = set()
    if os.path.exists(out_path):
        done = {json.loads(l)["slide_path"] for l in open(out_path, encoding="utf-8")}
    todo = [(seg, p) for seg, p in candidates(domain) if p not in done]
    todo = todo[: limit or None]
    print(f"domain={domain} done={len(done)} todo={len(todo)}", flush=True)
    model, model_v = make_model(), make_verifier()
    t0, kept = time.time(), 0
    with open(out_path, "a", encoding="utf-8") as f:
        for i, (seg, p) in enumerate(todo, 1):
            try:
                rec = process(model, model_v, seg, p, crop_dir)
            except Exception as e:  # keep going; failed slides are retried on the next run
                print(f"ERR {p}: {type(e).__name__}: {e}", flush=True); time.sleep(3); continue
            kept += sum(g["keep"] for g in rec["regions"])
            f.write(json.dumps(rec, ensure_ascii=False) + "\n"); f.flush()
            if i % 50 == 0 or i == len(todo) or limit:
                el = time.time() - t0
                print(f"[{i}/{len(todo)}] {el/i:.2f}s/slide ETA {(len(todo)-i)*el/i/3600:.1f}h kept={kept} | {rec['slide']} "
                      + ", ".join(f"{g['category']}:{g['status']}" for g in rec["regions"]), flush=True)


def report(domain):
    s = slug(domain)
    recs, seen = [], set()
    for l in open(os.path.join(IDX, f"figures_{s}.jsonl"), encoding="utf-8"):
        r = json.loads(l)
        if r["slide_path"] in seen:  # val/test share 244 identical segments -> same slide processed twice
            continue
        seen.add(r["slide_path"]); recs.append(r)
    status, kept = collections.Counter(), collections.Counter()
    slides_with = set()
    with open(os.path.join(IDX, f"figures_{s}_regions.csv"), "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["split", "course_id", "segment_id", "slide", "region", "status", "category", "first_pass_category",
                    "bbox_x1", "bbox_y1", "bbox_x2", "bbox_y2", "area", "description", "verify_reason", "crop_path", "slide_path"])
        for r in recs:
            for i, g in enumerate(r["regions"]):
                status[g["status"].split(":")[0] if g["status"] == "kept" else g["status"]] += 1
                if g["keep"]:
                    kept[g["category"]] += 1; slides_with.add(r["slide"])
                first = g["category"] if not g["verify_category"] else ""
                w.writerow([r["split"], r["course_id"], r["segment_id"], r["slide"], i, g["status"], g["category"], first,
                            *g["bbox"], g["area"], g["description"], g["verify_reason"], g["crop_path"], r["slide_path"]])
    n_reg = sum(len(r["regions"]) for r in recs)
    print(f"slides processed {len(recs)}, with >=1 kept figure {len(slides_with)} ({len(slides_with)/max(1,len(recs)):.1%})")
    print(f"regions detected {n_reg}, kept {sum(kept.values())}")
    print("kept by type:"); [print(f"  {n:6d}  {k}") for k, n in kept.most_common()]
    print("region status:"); [print(f"  {n:6d}  {k}") for k, n in status.most_common()]


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--domain", default="Computer Science & Information Technology")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--report", action="store_true")
    a = ap.parse_args()
    report(a.domain) if a.report else run(a.domain, a.limit)
