"""Re-create missing test-set crop PNGs from the manifest (slide_path + bbox), without the VLM.

Uses the same crop as scripts/vlm_regions.crop (pad 1% in 0-1000 units, full slide resolution), so a re-made
file has the same size as the original. crop_path values in the manifest do not change, so the manifest hash
recorded in allocation.md (tag testset-v2) stays valid. Crops are local only (crops/ is git-ignored).

  .venv/bin/python -m data_pipeline.recrop_testset [--manifest index/testset_v2/testset_manifest.csv] [--check]
"""
from __future__ import annotations

import argparse
import csv
import os

from PIL import Image

from src.common.config import resolve

PAD = 10  # 0.01 in 0-1000 units


def crop_box(r: dict, W: int, H: int) -> tuple[int, int, int, int]:
    x1, y1, x2, y2 = (int(r[k]) for k in ("bbox_x1", "bbox_y1", "bbox_x2", "bbox_y2"))
    return (int(max(0, x1 - PAD) * W / 1000), int(max(0, y1 - PAD) * H / 1000),
            int(min(1000, x2 + PAD) * W / 1000), int(min(1000, y2 + PAD) * H / 1000))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--manifest", default="index/testset_v2/testset_manifest.csv")
    ap.add_argument("--check", action="store_true", help="only report; also check existing crops have the expected size")
    a = ap.parse_args()
    rows = [r for r in csv.DictReader(open(resolve(a.manifest), encoding="utf-8-sig")) if r["status"] == "selected"]
    made, present, mismatch = [], 0, []
    for r in rows:
        out = resolve(r["crop_path"])
        im = Image.open(resolve(r["slide_path"]))
        box = crop_box(r, *im.size)
        if os.path.exists(out):
            present += 1
            with Image.open(out) as c:
                if c.size != (box[2] - box[0], box[3] - box[1]):
                    mismatch.append((r["test_id"], c.size, box))
            continue
        if not a.check:
            os.makedirs(os.path.dirname(out), exist_ok=True)
            im.convert("RGB").crop(box).save(out)
        made.append(r["test_id"])
    print(f"{'missing' if a.check else 'made'} {len(made)}, already present {present}, size mismatch {len(mismatch)}")
    for t in made:
        print(" ", t)
    for m in mismatch:
        print("  MISMATCH", *m)


if __name__ == "__main__":
    main()
