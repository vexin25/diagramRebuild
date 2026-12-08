"""Task 1 - run a VLM (Ollama) on the test set and write predictions for scripts/eval_structure.py.

  .venv/bin/python scripts/predict_structure.py --model qwen2.5vl:7b --name qwen25vl7b [--input crop|slide] [--limit N]
  .venv/bin/python scripts/eval_structure.py preds/qwen25vl7b.jsonl

--input crop  : the figure image of the test set (testset_auto_1000/<type>/CS-A####.png)
--input slide : the whole original slide with the figure marked by a red rectangle (the slide may hold several
                figures); the model must transcribe the marked one in slide context
The figure type is given to the model (task = structure extraction, not type classification). The JSON schema and
instructions are the ones used to build the ground truth (scripts/auto_testset.py), enforced via Ollama structured
output. Resumable: figures already in the output file are skipped; unparseable output is stored as annotation=null
(scores 0). Caveat: the GT was produced by qwen3.8:27b with --input crop and this exact prompt, so that setting
reproduces the GT and is not a valid system to evaluate.
"""
import argparse, base64, io, json, os, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from auto_testset import SCHEMAS, TYPE_DEF, annotate_prompt  # noqa: E402
from vlm_regions import BASE_URL  # noqa: E402
from PIL import Image  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def b64(path, max_side=1024, box=None):
    im = Image.open(path).convert("RGB")
    if box:  # mark the target figure on the full slide (0-1000 coords)
        from PIL import ImageDraw
        W, H = im.size; x1, y1, x2, y2 = box
        ImageDraw.Draw(im).rectangle([x1 * W / 1000, y1 * H / 1000, x2 * W / 1000, y2 * H / 1000], outline=(255, 0, 0),
                                     width=max(3, W // 300))
    if max(im.size) > max_side:
        im.thumbnail((max_side, max_side))
    buf = io.BytesIO(); im.save(buf, format="JPEG", quality=90)
    return base64.b64encode(buf.getvalue()).decode()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--name", required=True, help="system name -> preds/<name>.jsonl")
    ap.add_argument("--input", choices=["crop", "slide"], default="crop")
    ap.add_argument("--num-ctx", type=int, default=8192)
    ap.add_argument("--limit", type=int, default=0, help="only the first N figures of each type (smoke test)")
    a = ap.parse_args()
    from langchain_ollama import ChatOllama
    from ollama import ResponseError

    gts = [json.loads(l) for l in open(os.path.join(ROOT, "testset_auto_1000_annotations.jsonl"), encoding="utf-8")]
    if a.limit:
        seen = {}
        gts = [g for g in gts if seen.setdefault(g["type"], []).append(1) or len(seen[g["type"]]) <= a.limit]
    os.makedirs(os.path.join(ROOT, "preds"), exist_ok=True)
    out = os.path.join(ROOT, "preds", f"{a.name}.jsonl")
    done = {json.loads(l)["figure_id"] for l in open(out, encoding="utf-8")} if os.path.exists(out) else set()
    models = {t: ChatOllama(model=a.model, base_url=BASE_URL, temperature=0, format=s, reasoning=False,
                            num_ctx=a.num_ctx, num_predict=4096) for t, s in SCHEMAS.items()}
    todo = [g for g in gts if g["figure_id"] not in done]
    print(f"{a.name}: model={a.model} input={a.input} done={len(done)} todo={len(todo)}", flush=True)
    t0 = time.time()
    with open(out, "a", encoding="utf-8") as f:
        for i, g in enumerate(todo, 1):
            t = g["type"]
            if a.input == "crop":
                img, prompt = os.path.join(ROOT, g["image"]), annotate_prompt(t)
            else:
                img = os.path.join(ROOT, g["source"]["slide_path"])
                prompt = (f"This lecture slide contains a {TYPE_DEF[t]} marked with a red rectangle. Transcribe only the "
                          "figure inside the red rectangle (ignore the rest of the slide and the rectangle itself) into "
                          "the JSON structure.\n" + annotate_prompt(t).split("\n", 1)[1])
            box = g["source"]["bbox_0_1000"] if a.input == "slide" else None
            msg = {"role": "user", "content": [{"type": "text", "text": prompt},
                                              {"type": "image_url", "image_url": f"data:image/jpeg;base64,{b64(img, box=box)}"}]}
            t1 = time.time()
            try:
                ann, err = json.loads(models[t].invoke([msg]).content), ""
            except (json.JSONDecodeError, ResponseError) as ex:
                ann, err = None, f"{type(ex).__name__}: {ex}"[:300]
            f.write(json.dumps(dict(figure_id=g["figure_id"], type=t, annotation=ann, error=err, model=a.model,
                                    input=a.input, seconds=round(time.time() - t1, 2)), ensure_ascii=False) + "\n")
            f.flush()
            if i % 20 == 0 or i == len(todo):
                print(f"[{i}/{len(todo)}] {(time.time()-t0)/i:.1f}s/fig", flush=True)


if __name__ == "__main__":
    main()
