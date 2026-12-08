"""Re-create the kept crop PNGs of step 4 from index/figures_<slug>.jsonl (bbox + slide path), without the VLM.
Same crop() (pad 1%) as extract_figures.py, so the files are identical to the originals.
  .venv/bin/python scripts/rebuild_crops.py [--slug computer_science_information_technology]
"""
import argparse, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vlm_regions import crop  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ap = argparse.ArgumentParser(); ap.add_argument("--slug", default="computer_science_information_technology")
slug = ap.parse_args().slug
n = skipped = 0
for line in open(os.path.join(ROOT, "index", f"figures_{slug}.jsonl"), encoding="utf-8"):
    r = json.loads(line)
    for g in r["regions"]:
        if g.get("status") != "kept":
            continue
        out = os.path.join(ROOT, g["crop_path"])
        if os.path.exists(out):
            skipped += 1; continue
        os.makedirs(os.path.dirname(out), exist_ok=True)
        crop(os.path.join(ROOT, r["slide_path"]), g["bbox"]).save(out); n += 1
print(f"rebuilt {n}, already present {skipped}")
