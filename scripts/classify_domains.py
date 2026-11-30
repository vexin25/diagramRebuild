"""Step 2: course-level domain classification (15 domains) with Claude via the Message Batches API.

Input : index/courses.jsonl  (from build_index.py; one row per course with all summaries concatenated)
Output: index/course_domains.csv  (course_id, domain, confidence, rationale)

The authors of LecSlides-370K have not released domain labels (checked 2026-11-25: the HF dataset
yzlii/LecSlides-370K and GitHub zamling/LecSlides_370K contain no label file), so an LLM is used.
If labels are released later, put them in index/author_domains.csv (course_id,domain) and they will
override the LLM result in --collect.

Usage:
  python3 scripts/classify_domains.py --dry-run            # build requests + cost estimate, no API calls
  python3 scripts/classify_domains.py --sample 50          # classify 50 courses synchronously (sanity check)
  python3 scripts/classify_domains.py --submit             # submit all courses as batches (ids -> index/batches.json)
  python3 scripts/classify_domains.py --collect            # download results -> index/course_domains.csv
Needs `pip install anthropic` and ANTHROPIC_API_KEY (or an `ant auth login` profile) for every mode except --dry-run.
"""
import argparse, csv, json, os, random, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IDX = os.path.join(ROOT, "index")
MODEL = "claude-opus-5-5"
BATCH_SIZE = 10_000  # well under the 100k requests / 256 MB per-batch limit

# DRAFT taxonomy. The paper says "15 lecture areas, including business, natural sciences, computer
# sciences, and so on" but the full list could not be retrieved; replace with the paper's list if available.
DOMAINS = [
    "Business & Management",
    "Economics & Finance",
    "Computer Science & Information Technology",
    "Engineering & Technology",
    "Mathematics & Statistics",
    "Physics & Astronomy",
    "Chemistry & Materials Science",
    "Biology & Life Sciences",
    "Medicine & Health Sciences",
    "Earth & Environmental Sciences",
    "Social Sciences",
    "Education",
    "Humanities",
    "Arts & Design",
    "Law & Political Science",
]
assert len(DOMAINS) == 15

SYSTEM = f"""You classify university-style lectures into exactly one of 15 academic domains.
You receive the concatenated summaries of all slide segments of one lecture.
Pick the single domain that best describes the lecture's main subject matter (what is taught, not who the audience is).
Domains:
""" + "\n".join(f"- {d}" for d in DOMAINS) + """
Guidance: Social Sciences = psychology, sociology, anthropology, communication, geography (human).
Humanities = history, philosophy, religion, literature, languages, linguistics.
Education = pedagogy, teaching methods, school administration, study skills.
Medicine & Health Sciences includes nursing, pharmacy, public health, nutrition.
Engineering & Technology includes electrical, mechanical, civil, manufacturing; software/AI/networks go to Computer Science.
Give confidence high/medium/low and a rationale of at most 20 words."""

SCHEMA = {
    "type": "object",
    "properties": {
        "domain": {"type": "string", "enum": DOMAINS},
        "confidence": {"type": "string", "enum": ["high", "medium", "low"]},
        "rationale": {"type": "string"},
    },
    "required": ["domain", "confidence", "rationale"],
    "additionalProperties": False,
}


def load_courses():
    with open(os.path.join(IDX, "courses.jsonl"), encoding="utf-8") as f:
        return [json.loads(l) for l in f]


def params(course):
    # Full concatenated summary is sent (no truncation); the largest course is ~330k chars, well inside 1M context.
    return dict(
        model=MODEL,
        max_tokens=2048,  # thinking counts toward max_tokens; output itself is ~60 tokens
        output_config={"effort": "low", "format": {"type": "json_schema", "schema": SCHEMA}},
        system=SYSTEM,
        messages=[{"role": "user", "content": f"<lecture id=\"{course['course_id']}\">\n{course['concat_summary']}\n</lecture>"}],
    )


def parse_msg(msg):
    if msg.stop_reason == "refusal":
        return None, "refusal"
    text = next((b.text for b in msg.content if b.type == "text"), "")
    try:
        return json.loads(text), None
    except json.JSONDecodeError:
        return None, f"bad_json stop_reason={msg.stop_reason}"


def dry_run(courses):
    chars = sum(len(c["concat_summary"]) for c in courses)
    sys_tok = len(SYSTEM) / 4
    in_tok = chars / 4 + len(courses) * (sys_tok + 30)
    out_tok = len(courses) * 400  # rough: low-effort thinking + JSON
    # Batch API = 50% of list price. Opus 5.5 list: $4 in / $20 out per MTok.
    cost = in_tok / 1e6 * 4 * 0.5 + out_tok / 1e6 * 20 * 0.5
    print(f"courses={len(courses)}  est. input tokens≈{in_tok/1e6:.1f}M  output≈{out_tok/1e6:.1f}M")
    print(f"est. cost with {MODEL} via Batches (50% off): ≈ ${cost:,.0f}  (chars/4 heuristic; use count_tokens for exact)")
    print("example request:\n", json.dumps(params(courses[0]), ensure_ascii=False)[:1500])


def client():
    import anthropic
    return anthropic.Anthropic()


def sample(courses, n):
    import anthropic
    c = client()
    random.seed(0)
    for course in random.sample(courses, n):
        try:
            msg = c.messages.create(**params(course))
        except anthropic.RateLimitError:
            time.sleep(30); continue
        res, err = parse_msg(msg)
        print(course["course_id"], err or f"{res['domain']} [{res['confidence']}] {res['rationale']}",
              "|", course["concat_summary"][:120].replace("\n", " "))


def submit(courses):
    from anthropic.types.message_create_params import MessageCreateParamsNonStreaming
    from anthropic.types.messages.batch_create_params import Request
    c = client()
    path = os.path.join(IDX, "batches.json")
    done = json.load(open(path)) if os.path.exists(path) else []
    for i in range(len(done) * BATCH_SIZE, len(courses), BATCH_SIZE):
        chunk = courses[i:i + BATCH_SIZE]
        b = c.messages.batches.create(requests=[
            Request(custom_id=f"course-{x['course_id']}", params=MessageCreateParamsNonStreaming(**params(x)))
            for x in chunk])
        done.append(b.id)
        json.dump(done, open(path, "w"))
        print(f"submitted {b.id} courses {i}-{i+len(chunk)-1}")


def collect(courses):
    c = client()
    ids = json.load(open(os.path.join(IDX, "batches.json")))
    out, failed = {}, []
    for bid in ids:
        b = c.messages.batches.retrieve(bid)
        if b.processing_status != "ended":
            print(bid, "not finished:", b.request_counts); return
        for r in c.messages.batches.results(bid):
            cid = r.custom_id.removeprefix("course-")
            if r.result.type == "succeeded":
                res, err = parse_msg(r.result.message)
                if res: out[cid] = dict(res, source="llm:" + MODEL); continue
                failed.append((cid, err))
            else:
                failed.append((cid, r.result.type))
    auth = os.path.join(IDX, "author_domains.csv")
    if os.path.exists(auth):  # author-provided labels take precedence
        for row in csv.DictReader(open(auth, encoding="utf-8")):
            out[row["course_id"]] = dict(domain=row["domain"], confidence="", rationale="", source="author")
    with open(os.path.join(IDX, "course_domains.csv"), "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f); w.writerow(["course_id", "domain", "confidence", "rationale", "source"])
        for x in courses:
            r = out.get(x["course_id"])
            w.writerow([x["course_id"]] + ([r["domain"], r["confidence"], r["rationale"], r["source"]] if r else ["", "", "", ""]))
    print(f"labeled {len(out)}/{len(courses)}; failed {len(failed)} (rerun those): {failed[:10]}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--dry-run", action="store_true"); g.add_argument("--sample", type=int)
    g.add_argument("--submit", action="store_true"); g.add_argument("--collect", action="store_true")
    a = ap.parse_args()
    cs = load_courses()
    if a.dry_run: dry_run(cs)
    elif a.sample: sample(cs, a.sample)
    elif a.submit: submit(cs)
    else: collect(cs)
