"""Group near-duplicate kept crops (step 4 output) with a perceptual hash. Nothing is deleted.

dHash 256-bit (17x16 grayscale gradient) per crop. Star clustering (no transitive chaining): crops are visited from
largest to smallest; each joins the first existing representative within MAX_DIST bits and 15% aspect ratio, else it
becomes a new representative. Candidates come from 16 x 16-bit band buckets, so every representative within
MAX_DIST (<16) bits is found (pigeonhole).
(An earlier 64-bit hash + union-find version chained unrelated sparse tables into one 512-crop group.)

Output: index/figures_<slug>_dedup.csv
  every kept crop + dup_group, group_size, is_representative, dup_kind
  dup_kind: unique | same_course_adjacent (animation build / repeated slide within a few pages)
            | same_course | cross_course
Representative per group = largest crop area (later build steps of an animation usually contain the most content).
"""
import argparse, collections, csv, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IDX = os.path.join(ROOT, "index")
MAX_DIST = 15  # of 256 bits
ADJ_PAGES = 3


def load(r):
    """crop file, or (if it was deleted) the same crop cut from the slide in memory"""
    p = os.path.join(ROOT, r["crop_path"])
    if os.path.exists(p):
        return Image.open(p)
    from vlm_regions import crop
    return crop(os.path.join(ROOT, r["slide_path"]), [int(r[k]) for k in ["bbox_x1", "bbox_y1", "bbox_x2", "bbox_y2"]])


def dhash(im):
    im = im.convert("L").resize((17, 16), Image.LANCZOS)
    px = list(im.getdata())
    v = 0
    for r in range(16):
        for c in range(16):
            v = (v << 1) | (px[r * 17 + c] > px[r * 17 + c + 1])
    return v


def main(slug):
    src = os.path.join(IDX, f"figures_{slug}_regions.csv")
    rows = [r for r in csv.DictReader(open(src, encoding="utf-8-sig")) if r["status"] == "kept"]
    for i, r in enumerate(rows):
        im = load(r)
        r["hash"] = dhash(im)
        w, h = im.size
        r["aspect"] = w / h; r["px_area"] = w * h
        if i % 5000 == 0:
            print(f"hashed {i}/{len(rows)}", file=sys.stderr)

    order = sorted(range(len(rows)), key=lambda i: -rows[i]["px_area"])  # largest first -> becomes representative
    buckets = collections.defaultdict(list)  # band -> representative indices
    groups = {}
    for i in order:
        r = rows[i]
        bands = [(b, (r["hash"] >> (16 * b)) & 0xFFFF) for b in range(16)]
        best = None
        for key in bands:
            for j in buckets.get(key, ()):
                rj = rows[j]
                d = bin(r["hash"] ^ rj["hash"]).count("1")
                if d <= MAX_DIST and abs(r["aspect"] - rj["aspect"]) / max(r["aspect"], rj["aspect"]) < 0.15:
                    if best is None or d < best[0]:
                        best = (d, j)
        if best:
            groups[best[1]].append(i)
        else:
            groups[i] = [i]
            for key in bands:
                buckets[key].append(i)

    def page(r):
        return int(r["slide"].split("_")[1])

    out_rows, kinds = [], collections.Counter()
    for gid, (root, members) in enumerate(sorted(groups.items(), key=lambda kv: -len(kv[1]))):
        ms = [rows[i] for i in members]
        rep = rows[root]
        courses = {r["course_id"] for r in ms}
        if len(ms) == 1:
            kind = "unique"
        elif len(courses) > 1:
            kind = "cross_course"
        else:
            pages = sorted(page(r) for r in ms)
            kind = "same_course_adjacent" if max(b - a for a, b in zip(pages, pages[1:])) <= ADJ_PAGES else "same_course"
        kinds[kind] += len(ms)
        for r in ms:
            out_rows.append(dict(dup_group=gid, group_size=len(ms), is_representative=int(r is rep), dup_kind=kind,
                                 dhash=f"{r['hash']:016x}", **{k: r[k] for k in
                                 ["split", "course_id", "segment_id", "slide", "region", "category", "crop_path"]}))
    out = os.path.join(IDX, f"figures_{slug}_dedup.csv")
    with open(out, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(out_rows[0])); w.writeheader(); w.writerows(out_rows)

    n, g = len(rows), len(groups)
    print(f"kept crops {n} -> {g} groups after dedup ({n - g} duplicates, {(n - g) / n:.1%})")
    for k, v in kinds.most_common():
        print(f"  {v:6d} crops in {k}")
    splits = collections.Counter()
    for members in groups.values():
        ss = {rows[i]["split"] for i in members}
        if len(ss) > 1:
            splits["|".join(sorted(ss))] += 1
    print("groups spanning several splits (leakage risk):", dict(splits))
    big = sorted(groups.values(), key=len, reverse=True)[:5]  # noqa
    print("largest groups:", [(len(m), rows[m[0]]["category"], rows[m[0]]["crop_path"]) for m in big])


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--slug", default="computer_science_information_technology")
    main(ap.parse_args().slug)
