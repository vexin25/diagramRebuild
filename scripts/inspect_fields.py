"""Check all fields in LecSlides-370K summary/qa JSON; confirm no domain / OCR fields."""
import json, re, collections, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SUSPECT = re.compile(r"domain|subject|field|category|topic|discipline|label|ocr|text|caption", re.I)

def walk(obj, prefix, counter):
    if isinstance(obj, dict):
        for k, v in obj.items():
            p = f"{prefix}.{k}" if prefix else k
            counter[p] += 1
            walk(v, p, counter)
    elif isinstance(obj, list) and obj and isinstance(obj[0], dict):  # list of dicts
        for v in obj: walk(v, prefix + "[]", counter)

for kind in ["summary", "qa"]:
    for split in ["train", "val", "test"]:
        fn = f"LecSlides-370K_{kind}_{split}.json"
        data = json.load(open(os.path.join(ROOT, fn)))
        c = collections.Counter()
        for r in data: walk(r, "", c)
        types = None
        if kind == "qa":
            types = collections.Counter()
            shapes = collections.Counter(type(r["qa_pair"]).__name__ for r in data)
            print("   qa_pair shapes:", dict(shapes))
            for r in data:
                qs = r["qa_pair"] if isinstance(r["qa_pair"], list) else [r["qa_pair"]]
                for q in qs: types[q.get("type")] += 1
        print(f"{fn}: {len(data)} records")
        for k, n in sorted(c.items()):
            print(f"   {k:28s} {n:>8d}{'   <-- SUSPECT' if SUSPECT.search(k) else ''}")
        if types: print("   qa types:", dict(types))
