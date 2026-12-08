"""Build the 1,000-figure test set (CS domain) with manual screening and a recorded removal reason per figure.

Procedure (for the paper's dataset section):
  population : index/target_figures_cs.csv  (VLM-kept crops, near-duplicate groups collapsed to one representative)
  quotas     : flowchart 200, architecture 200, cycle 150, matrix 150, bar_chart 100, pie_chart 100, line_chart 100
  sampling   : per class, random order (seed 2026) with at most MAX_PER_COURSE figures per course; the first
               ceil(1.2 x quota) go to screening, the rest stay in order as reserve
  screening  : a person marks each candidate keep / or one removal reason (REASONS)
  final      : per class the first `quota` kept candidates in sampling order; kept ones beyond the quota are
               "surplus" (valid, unused). Figures beyond the per-course cap are appended after the reserve
               (over_cap=1) and are used only if a class runs out.

  .venv/bin/python scripts/make_testset.py sample           # -> index/testset/candidates.csv + testset_review.html
  .venv/bin/python scripts/make_testset.py sample --domain business   # -> index/testset_business/candidates.csv
  (screen in the browser, Export CSV -> index/testset/screening.csv)
  .venv/bin/python scripts/make_testset.py status           # per-class progress, shortfall
  .venv/bin/python scripts/make_testset.py supplement       # shortfall -> next reserve candidates into the page
  .venv/bin/python scripts/make_testset.py finalize         # -> testset_1000/ + index/testset/{final,screening_log}.csv + summary
"""
import argparse, collections, csv, html, json, math, os, random, shutil, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IDX = os.path.join(ROOT, "index")
TS = os.path.join(IDX, "testset")
OUT_DIR = os.path.join(ROOT, "testset_1000")
QUOTA = {"flowchart": 200, "architecture": 200, "cycle": 150, "matrix": 150,
         "bar_chart": 100, "pie_chart": 100, "line_chart": 100}
OVERSAMPLE = 1.2
SEED = 2026
MAX_PER_COURSE = 2
REASONS = [  # value, short UI label, definition (goes into the paper table)
    ("keep", "保留", "valid figure of the labeled type"),
    ("misclassified", "分類錯誤", "a figure, but not of the labeled type"),
    ("not_figure", "非圖表", "screenshot, photo, decorative art or plain text that passed the VLM filter"),
    ("blurry", "太模糊", "too low-resolution or blurry to read labels / values"),
    ("too_simple", "太簡單", "too little structure (e.g. only two boxes, a single bar/arrow)"),
    ("bad_crop", "裁切不完整", "crop cuts off part of the figure or contains several unrelated figures"),
    ("duplicate", "重複", "same figure as another candidate (missed by near-duplicate grouping)"),
]
TYPES = list(QUOTA)


def read_csv(p):
    return list(csv.DictReader(open(p, encoding="utf-8-sig")))


def write_csv(p, rows, cols):
    with open(p, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore"); w.writeheader(); w.writerows(rows)


DOMAIN_TS = {"cs": TS, "business": os.path.join(IDX, "testset_business")}  # candidate list per domain


def sample(domain="cs"):
    """per-domain candidate order; the manual review page is only built for CS"""
    ts = DOMAIN_TS[domain]
    os.makedirs(ts, exist_ok=True)
    pop = read_csv(os.path.join(IDX, f"target_figures_{domain}.csv"))
    rnd = random.Random(SEED)
    out = []
    for t in TYPES:
        rows = [r for r in pop if r["target_type"] == t]
        rows.sort(key=lambda r: r["crop_path"]); rnd.shuffle(rows)
        per, ordered, over = collections.Counter(), [], []
        for r in rows:
            per[r["course_id"]] += 1
            r["over_cap"] = int(per[r["course_id"]] > MAX_PER_COURSE)
            (over if r["over_cap"] else ordered).append(r)
        ordered += over  # over-cap figures only enter as the very last reserve
        n_screen = math.ceil(QUOTA[t] * OVERSAMPLE)
        for i, r in enumerate(ordered):
            r.update(order=i, batch=1 if i < n_screen else 0)  # batch 0 = reserve
            out.append(r)
        print(f"{t:13s} quota {QUOTA[t]:4d} screen {min(n_screen, len(ordered)):4d} reserve {max(0, len(ordered) - n_screen):5d}")
    cols = ["target_type", "order", "batch", "over_cap"] + [c for c in pop[0] if c != "target_type"]
    write_csv(os.path.join(ts, "candidates.csv"), out, cols)
    if domain == "cs":
        build_page()


def build_page():
    cands = [r for r in read_csv(os.path.join(TS, "candidates.csv")) if r["batch"] != "0"]
    cards = []
    for i, r in enumerate(cands):
        x1, y1, x2, y2 = (int(r[k]) / 10 for k in ["bbox_x1", "bbox_y1", "bbox_x2", "bbox_y2"])
        btns = "".join(f'<button data-v="{v}" title="{html.escape(d)}">{k+1} {lab}</button>'
                       for k, (v, lab, d) in enumerate(REASONS))
        opts = "".join(f"<option>{t}</option>" for t in TYPES + ["hierarchy", "other_diagram", "other_chart", "table"])
        cards.append(f'''<div class="card" data-key="{html.escape(r["crop_path"])}" data-t="{r["target_type"]}" data-b="{r["batch"]}">
<div class="hd"><b>{r["target_type"]}</b> #{int(r["order"])+1} · 批次{r["batch"]} <span>{r["slide"]} · {html.escape(r["description"])}</span></div>
<div class="imgs"><a href="{html.escape(r["crop_path"])}" target="_blank"><img class="crop" loading="lazy" src="{html.escape(r["crop_path"])}"></a>
<div class="slide"><img loading="lazy" src="{html.escape(r["slide_path"])}"><div class="box" style="left:{x1}%;top:{y1}%;width:{x2-x1}%;height:{y2-y1}%"></div></div></div>
<div class="sz"></div><div class="btns">{btns}<select><option value="">真正類型…</option>{opts}</select>
<input placeholder="備註（選填）"></div></div>''')
    filt = "".join(f'<option value="{t}">{t}</option>' for t in TYPES)
    page = f'''<!doctype html><html lang="zh-Hant"><meta charset="utf-8"><title>測試集篩選（1000 張）</title>
<style>
body{{font:14px system-ui,sans-serif;margin:0;background:#f4f4f5;color:#18181b}}
header{{position:sticky;top:0;background:#fff;border-bottom:1px solid #ddd;padding:8px 16px;display:flex;flex-wrap:wrap;gap:14px;align-items:center;z-index:2}}
main{{display:grid;grid-template-columns:repeat(auto-fill,minmax(680px,1fr));gap:12px;padding:12px}}
.card{{background:#fff;border:2px solid #ddd;border-radius:8px;padding:8px}} .card.cur{{outline:3px solid #2563eb}}
.card.keep{{border-color:#16a34a}} .card.del{{border-color:#dc2626;opacity:.6}} .card.hide{{display:none}}
.hd span{{color:#71717a}} .imgs{{display:flex;gap:8px;margin:6px 0;align-items:flex-start}}
.crop{{max-width:380px;max-height:300px;border:1px solid #ccc}}
.slide{{position:relative;width:260px}} .slide img{{width:260px;display:block;border:1px solid #ccc}}
.box{{position:absolute;border:2px solid #dc2626}} .sz{{color:#71717a;font-size:12px}}
.btns button{{margin:2px;padding:3px 7px;border:1px solid #bbb;border-radius:4px;background:#fafafa;cursor:pointer}}
.btns button.on{{background:#18181b;color:#fff}} .btns input{{width:160px}}
#counts span{{margin-right:10px}}
</style>
<header><b>測試集篩選</b><select id="f"><option value="">全部類型</option>{filt}</select>
<label><input type="checkbox" id="todo"> 只看未標記</label><span id="counts"></span>
<span>鍵盤：1–7 標記並跳下一張、J/K 移動、點裁切圖看原尺寸</span><button id="exp">Export CSV</button></header>
<main>{"".join(cards)}</main>
<script>
const KEY="testset_screen_v1", st=JSON.parse(localStorage.getItem(KEY)||"{{}}"), Q={json.dumps(QUOTA)};
const R={json.dumps([v for v, _, _ in REASONS])};
const cards=[...document.querySelectorAll(".card")]; let cur=0;
cards.forEach(c=>{{const im=c.querySelector(".crop");im.onload=()=>c.querySelector(".sz").textContent=`裁切圖 ${{im.naturalWidth}}×${{im.naturalHeight}} px`;}});
function vis(){{return cards.filter(c=>!c.classList.contains("hide"))}}
function paint(c){{const s=st[c.dataset.key]||{{}};
 c.querySelectorAll("button").forEach(b=>b.classList.toggle("on",b.dataset.v===s.label));
 c.querySelector("select").value=s.true_type||""; c.querySelector("input").value=s.note||"";
 c.classList.toggle("keep",s.label==="keep"); c.classList.toggle("del",!!s.label&&s.label!=="keep");}}
function filter(){{const f=document.getElementById("f").value, td=document.getElementById("todo").checked;
 cards.forEach(c=>c.classList.toggle("hide",(f&&c.dataset.t!==f)||(td&&!!st[c.dataset.key]?.label&&!c.classList.contains("cur"))));}}
function counts(){{const k={{}},n={{}};cards.forEach(c=>{{const t=c.dataset.t,l=st[c.dataset.key]?.label;n[t]=(n[t]||0)+1;if(l==="keep")k[t]=(k[t]||0)+1;}});
 document.getElementById("counts").innerHTML=Object.keys(Q).map(t=>`<span style="color:${{(k[t]||0)>=Q[t]?"#16a34a":"#18181b"}}">${{t}} ${{k[t]||0}}/${{Q[t]}}</span>`).join("")+
 `<span>已標記 ${{cards.filter(c=>st[c.dataset.key]?.label).length}}/${{cards.length}}</span>`;}}
function save(){{localStorage.setItem(KEY,JSON.stringify(st));counts();}}
function upd(c,patch){{st[c.dataset.key]={{...(st[c.dataset.key]||{{}}),...patch}};paint(c);save();}}
function focus(i){{const v=vis();if(!v.length)return;cur=Math.max(0,Math.min(i,v.length-1));
 cards.forEach(c=>c.classList.remove("cur"));v[cur].classList.add("cur");v[cur].scrollIntoView({{block:"center"}});}}
cards.forEach(c=>{{paint(c);
 c.querySelectorAll("button").forEach(b=>b.onclick=()=>upd(c,{{label:b.dataset.v}}));
 c.querySelector("select").onchange=e=>upd(c,{{true_type:e.target.value,label:"misclassified"}});
 c.querySelector("input").onchange=e=>upd(c,{{note:e.target.value}});}});
document.getElementById("f").onchange=()=>{{filter();focus(0)}}; document.getElementById("todo").onchange=()=>{{filter();focus(0)}};
document.onkeydown=e=>{{if(["SELECT","INPUT"].includes(e.target.tagName))return; const v=vis();
 if(e.key>="1"&&e.key<=String(R.length)&&v[cur]){{upd(v[cur],{{label:R[+e.key-1]}});focus(cur+1);}}
 if(e.key==="j")focus(cur+1); if(e.key==="k")focus(cur-1);}};
document.getElementById("exp").onclick=()=>{{const esc=s=>'"'+String(s||"").replace(/"/g,'""')+'"';
 const rows=[["crop_path","target_type","label","true_type","note"],...cards.map(c=>{{const s=st[c.dataset.key]||{{}};return [c.dataset.key,c.dataset.t,s.label,s.true_type,s.note]}})];
 const a=document.createElement("a");a.href=URL.createObjectURL(new Blob(["\\ufeff"+rows.map(r=>r.map(esc).join(",")).join("\\n")],{{type:"text/csv"}}));
 a.download="screening.csv";a.click();}};
save();focus(0);
</script></html>'''
    open(os.path.join(ROOT, "testset_review.html"), "w", encoding="utf-8").write(page)
    print(f"{len(cands)} cards -> testset_review.html")


def load_state():
    cands = read_csv(os.path.join(TS, "candidates.csv"))
    p = os.path.join(TS, "screening.csv")
    lab = {r["crop_path"]: r for r in read_csv(p)} if os.path.exists(p) else {}
    return cands, lab


def status(verbose=True):
    cands, lab = load_state()
    need = {}
    for t in TYPES:
        cs = [c for c in cands if c["target_type"] == t and c["batch"] != "0"]
        labs = collections.Counter(lab[c["crop_path"]]["label"] or "(未標記)" if c["crop_path"] in lab else "(未標記)" for c in cs)
        kept, todo = labs["keep"], labs["(未標記)"]
        need[t] = max(0, QUOTA[t] - kept - todo)
        if verbose:
            print(f"{t:13s} screened {len(cs)-todo:4d}/{len(cs):4d} keep {kept:4d}/{QUOTA[t]:4d}  shortfall {need[t]:3d}  "
                  + ", ".join(f"{k}:{v}" for k, v in labs.most_common() if k not in ("keep", "(未標記)")))
    return cands, need


def supplement():
    cands, need = status(False)
    nxt = max(int(c["batch"]) for c in cands) + 1
    for t, n in need.items():
        if not n:
            continue
        keep_rate = 0.8
        add = math.ceil(n / keep_rate)
        res = [c for c in cands if c["target_type"] == t and c["batch"] == "0"]
        res.sort(key=lambda c: int(c["order"]))
        for c in res[:add]:
            c["batch"] = str(nxt)
        print(f"{t}: shortfall {n} -> {min(add, len(res))} reserve candidates added as batch {nxt}"
              + ("  (RESERVE EXHAUSTED)" if len(res) < add else ""))
    write_csv(os.path.join(TS, "candidates.csv"), cands, list(cands[0]))
    build_page()


def finalize():
    cands, lab = load_state()
    final, log, short = [], [], {}
    for t in TYPES:
        cs = sorted([c for c in cands if c["target_type"] == t and c["batch"] != "0"], key=lambda c: int(c["order"]))
        k = 0
        for c in cs:
            l = lab.get(c["crop_path"], {})
            label = l.get("label") or "unscreened"
            if label == "keep":
                k += 1
                label = "keep" if k <= QUOTA[t] else "surplus"
            row = dict(c, decision=label, true_type=l.get("true_type", ""), note=l.get("note", ""))
            log.append(row)
            if label == "keep":
                final.append(row)
        if k < QUOTA[t]:
            short[t] = QUOTA[t] - k
    cols = ["target_type", "order", "batch", "over_cap", "decision", "true_type", "note", "split", "course_id", "segment_id",
            "slide", "region", "category", "bbox_x1", "bbox_y1", "bbox_x2", "bbox_y2", "description", "crop_path", "slide_path"]
    write_csv(os.path.join(TS, "screening_log.csv"), log, cols)
    if short:
        print("NOT FINAL - shortfall:", short, "-> run `supplement`, screen, then finalize again"); return
    if os.path.isdir(OUT_DIR):
        shutil.rmtree(OUT_DIR)
    for i, r in enumerate(final, 1):
        d = os.path.join(OUT_DIR, r["target_type"]); os.makedirs(d, exist_ok=True)
        r["figure_id"] = f"CS-{i:04d}"
        dst = os.path.join(d, f"{r['figure_id']}_{os.path.basename(r['crop_path'])}")
        shutil.copy2(os.path.join(ROOT, r["crop_path"]), dst)
        r["file"] = os.path.relpath(dst, ROOT)
    write_csv(os.path.join(TS, "final.csv"), final, ["figure_id", "file"] + cols)
    write_csv(os.path.join(OUT_DIR, "labels.csv"), final, ["figure_id", "file", "target_type", "split", "course_id",
                                                           "segment_id", "slide", "slide_path", "bbox_x1", "bbox_y1", "bbox_x2", "bbox_y2"])
    # summary table for the paper
    reasons = [v for v, _, _ in REASONS if v != "keep"]
    lines = ["| type | screened | " + " | ".join(reasons) + " | kept | surplus | final |",
             "|---" * (len(reasons) + 5) + "|"]
    tot = collections.Counter()
    for t in TYPES:
        c = collections.Counter(r["decision"] for r in log if r["target_type"] == t and r["decision"] != "unscreened")
        n = sum(c.values()); kept = c["keep"] + c["surplus"]
        vals = [n] + [c[x] for x in reasons] + [kept, c["surplus"], c["keep"]]
        tot.update(dict(zip(["n"] + reasons + ["kept", "surplus", "final"], vals)))
        lines.append(f"| {t} | " + " | ".join(str(v) for v in vals) + " |")
    lines.append("| **total** | " + " | ".join(str(tot[k]) for k in ["n"] + reasons + ["kept", "surplus", "final"]) + " |")
    defs = "\n".join(f"- `{v}`: {d}" for v, _, d in REASONS)
    md = (f"# CS test set screening summary\n\nPopulation: index/target_figures_cs.csv (near-duplicates collapsed). "
          f"Sampling seed {SEED}, at most {MAX_PER_COURSE} figures per course per class (over-cap figures used: "
          f"{sum(r['over_cap'] == '1' for r in final)}), oversampling x{OVERSAMPLE}.\n\n"
          + "\n".join(lines) + "\n\nRemoval reasons:\n" + defs + "\n")
    open(os.path.join(TS, "screening_summary.md"), "w", encoding="utf-8").write(md)
    print(md)
    print(f"final {len(final)} figures -> {OUT_DIR}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["sample", "status", "supplement", "finalize"])
    ap.add_argument("--domain", choices=list(DOMAIN_TS), default="cs", help="sample only; the manual steps are CS only")
    a = ap.parse_args()
    if a.cmd == "sample":
        sample(a.domain)
    else:
        {"status": status, "supplement": supplement, "finalize": finalize}[a.cmd]()
