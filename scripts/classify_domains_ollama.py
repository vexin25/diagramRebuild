"""Step 2 (local): course-level 15-domain classification with Ollama qwen3.8:27b, set up like slideRAG
(langchain_ollama.ChatOllama, temperature=0, OLLAMA_MODEL / OLLAMA_BASE_URL env vars).

Input : index/courses.jsonl
Output: index/course_domains_ollama.jsonl  (appended per course -> resumable; rerun skips finished courses)
        index/course_domains.csv           (written by --export; author labels in index/author_domains.csv win)

Usage:
  .venv/bin/python scripts/classify_domains_ollama.py --limit 20      # quick check
  .venv/bin/python scripts/classify_domains_ollama.py                 # all courses (resumes)
  .venv/bin/python scripts/classify_domains_ollama.py --export        # build the CSV
Taxonomy, system prompt and JSON schema are shared with classify_domains.py.
"""
import argparse, csv, json, os, sys, time
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from classify_domains import DOMAINS, SYSTEM, SCHEMA  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IDX = os.path.join(ROOT, "index")
OUT = os.path.join(IDX, "course_domains_ollama.jsonl")
MODEL = os.getenv("OLLAMA_MODEL", "qwen3.8:27b")
NUM_CTX = 16384
CHAR_BUDGET = 48_000  # ~12k tokens; leaves room for system prompt + answer inside NUM_CTX


def fit(course):
    """Return (text, truncated). Over-long courses keep evenly spaced segment summaries across the whole course."""
    text = course["concat_summary"]
    if len(text) <= CHAR_BUDGET:
        return text, False
    parts = text.split("\n")
    avg = len(text) / len(parts)
    k = max(1, int(CHAR_BUDGET / (avg + 1)))
    step = len(parts) / k
    picked = [parts[int(i * step)] for i in range(k)]
    while len("\n".join(picked)) > CHAR_BUDGET and len(picked) > 1:
        picked = picked[::2] if len(picked) > 2 else picked[:1]
    return "\n".join(picked)[:CHAR_BUDGET], True


def make_model(think):
    from langchain_ollama import ChatOllama
    return ChatOllama(model=MODEL, base_url=os.getenv("OLLAMA_BASE_URL", "http://localhost:11434"),
                      temperature=0, format=SCHEMA, reasoning=think, num_ctx=NUM_CTX)


def classify(model, course):
    text, truncated = fit(course)
    for attempt in range(3):
        try:
            r = model.invoke([("system", SYSTEM), ("human", f'<lecture id="{course["course_id"]}">\n{text}\n</lecture>')])
            d = json.loads(r.content)
            if d.get("domain") in DOMAINS:
                return dict(course_id=course["course_id"], domain=d["domain"], confidence=d.get("confidence", ""),
                            rationale=d.get("rationale", ""), truncated=truncated, source="llm:" + MODEL, error="")
            err = f"invalid domain {d.get('domain')!r}"
        except Exception as e:  # connection hiccups / malformed JSON: retry
            err = f"{type(e).__name__}: {e}"
            time.sleep(5)
    return dict(course_id=course["course_id"], domain="", confidence="", rationale="", truncated=truncated,
                source="llm:" + MODEL, error=err)


def load_done():
    done = {}
    if os.path.exists(OUT):
        for l in open(OUT, encoding="utf-8"):
            r = json.loads(l)
            if not r["error"]:
                done[r["course_id"]] = r
    return done


def run(limit, workers, think):
    courses = [json.loads(l) for l in open(os.path.join(IDX, "courses.jsonl"), encoding="utf-8")]
    done = load_done()
    todo = [c for c in courses if c["course_id"] not in done][: limit or None]
    print(f"model={MODEL} think={think} total={len(courses)} done={len(done)} todo={len(todo)}", flush=True)
    model = make_model(think)
    t0 = time.time()
    with open(OUT, "a", encoding="utf-8") as f, ThreadPoolExecutor(workers) as ex:
        for i, r in enumerate(ex.map(lambda c: classify(model, c), todo), 1):
            f.write(json.dumps(r, ensure_ascii=False) + "\n"); f.flush()
            if i % 100 == 0 or i == len(todo) or limit:
                el = time.time() - t0
                print(f"[{i}/{len(todo)}] {el/i:.2f}s/course ETA {(len(todo)-i)*el/i/3600:.1f}h | "
                      f"{r['course_id']} {r['domain'] or 'ERR '+r['error']}", flush=True)


def export():
    courses = [json.loads(l)["course_id"] for l in open(os.path.join(IDX, "courses.jsonl"), encoding="utf-8")]
    res = load_done()
    auth = os.path.join(IDX, "author_domains.csv")
    if os.path.exists(auth):
        for row in csv.DictReader(open(auth, encoding="utf-8")):
            res[row["course_id"]] = dict(domain=row["domain"], confidence="", rationale="", truncated="", source="author")
    cols = ["domain", "confidence", "rationale", "truncated", "source"]
    with open(os.path.join(IDX, "course_domains.csv"), "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f); w.writerow(["course_id"] + cols)
        for cid in courses:
            r = res.get(cid, {})
            w.writerow([cid] + [r.get(k, "") for k in cols])
    from collections import Counter
    print(f"labeled {len(res)}/{len(courses)}")
    for d, n in Counter(r["domain"] for r in res.values()).most_common():
        print(f"  {n:6d}  {d}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--workers", type=int, default=1, help="concurrent requests (server OLLAMA_NUM_PARALLEL caps this)")
    ap.add_argument("--think", action="store_true", help="enable qwen thinking (~3x slower)")
    ap.add_argument("--export", action="store_true")
    a = ap.parse_args()
    export() if a.export else run(a.limit, a.workers, a.think)
