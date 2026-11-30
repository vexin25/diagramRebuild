"""Build a local HTML page to spot-check kept crops (stratified sample per category, representatives only).

  .venv/bin/python scripts/make_review.py --per-cat 20          -> review_cs.html (open in a browser)
Mark each card, click "Export CSV" -> save as index/review_cs.csv, then:
  .venv/bin/python scripts/make_review.py --score index/review_cs.csv
"""
import argparse, collections, csv, html, json, os, random

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IDX = os.path.join(ROOT, "index")
SLUG = "computer_science_information_technology"
LABELS = [("ok", "正確"), ("wrong_type", "類型錯"), ("screenshot", "截圖"), ("photo", "照片"),
          ("decorative", "裝飾/logo"), ("text", "純文字/程式碼"), ("bad_crop", "框不完整/切錯")]


def load():
    dedup = {r["crop_path"]: r for r in csv.DictReader(open(os.path.join(IDX, f"figures_{SLUG}_dedup.csv"), encoding="utf-8-sig"))}
    regs = [r for r in csv.DictReader(open(os.path.join(IDX, f"figures_{SLUG}_regions.csv"), encoding="utf-8-sig"))
            if r["status"] == "kept"]
    for r in regs:
        d = dedup[r["crop_path"]]
        r["is_rep"], r["group_size"], r["dup_kind"] = d["is_representative"] == "1", int(d["group_size"]), d["dup_kind"]
    return regs


def build(per_cat, seed):
    regs = [r for r in load() if r["is_rep"]]
    by = collections.defaultdict(list)
    for r in regs:
        by[r["category"]].append(r)
    rnd = random.Random(seed)
    sample = []
    for cat in sorted(by):
        sample += rnd.sample(by[cat], min(per_cat, len(by[cat])))
    cats = sorted(by)
    cards = []
    for i, r in enumerate(sample):
        x1, y1, x2, y2 = (int(r[k]) / 10 for k in ["bbox_x1", "bbox_y1", "bbox_x2", "bbox_y2"])
        key = r["crop_path"]
        btns = "".join(f'<button data-v="{v}">{t}</button>' for v, t in LABELS)
        opts = "".join(f"<option>{c}</option>" for c in cats)
        cards.append(f'''<div class="card" data-key="{html.escape(key)}" data-cat="{r["category"]}">
<div class="hd"><b>{i+1}. {r["category"]}</b> <span>{r["slide"]} · {html.escape(r["description"])}</span></div>
<div class="imgs"><img class="crop" loading="lazy" src="{html.escape(key)}">
<div class="slide"><img loading="lazy" src="{html.escape(r["slide_path"])}"><div class="box" style="left:{x1}%;top:{y1}%;width:{x2-x1}%;height:{y2-y1}%"></div></div></div>
<div class="btns">{btns}<select title="正確類型（類型錯時）"><option value="">正確類型…</option>{opts}</select></div></div>''')
    page = f'''<!doctype html><html lang="zh-Hant"><meta charset="utf-8"><title>CS 裁切圖抽查</title>
<style>
body{{font:14px system-ui,sans-serif;margin:0;background:#f4f4f5;color:#18181b}}
header{{position:sticky;top:0;background:#fff;border-bottom:1px solid #ddd;padding:8px 16px;display:flex;gap:16px;align-items:center;z-index:2}}
main{{display:grid;grid-template-columns:repeat(auto-fill,minmax(620px,1fr));gap:12px;padding:12px}}
.card{{background:#fff;border:2px solid #ddd;border-radius:8px;padding:8px}}
.card.done{{border-color:#16a34a}} .card.bad{{border-color:#dc2626}}
.hd span{{color:#71717a}} .imgs{{display:flex;gap:8px;margin:6px 0;align-items:flex-start}}
.crop{{max-width:300px;max-height:240px;border:1px solid #ccc;background:repeating-conic-gradient(#eee 0 25%,#fff 0 50%) 50%/16px 16px}}
.slide{{position:relative;width:300px}} .slide img{{width:300px;display:block;border:1px solid #ccc}}
.box{{position:absolute;border:2px solid #dc2626}}
.btns button{{margin:2px;padding:3px 8px;border:1px solid #bbb;border-radius:4px;background:#fafafa;cursor:pointer}}
.btns button.on{{background:#18181b;color:#fff}}
</style>
<header><b>CS 裁切圖抽查</b><span id="prog"></span><span>鍵盤：1–7 標記目前卡片，J/K 上下移動</span><button id="exp">Export CSV</button></header>
<main>{"".join(cards)}</main>
<script>
const KEY="review_cs_v1", st=JSON.parse(localStorage.getItem(KEY)||"{{}}");
const cards=[...document.querySelectorAll(".card")]; let cur=0;
function paint(c){{const s=st[c.dataset.key]||{{}};
 c.querySelectorAll("button").forEach(b=>b.classList.toggle("on",b.dataset.v===s.label));
 c.querySelector("select").value=s.true_cat||"";
 c.classList.toggle("done",!!s.label); c.classList.toggle("bad",!!s.label&&s.label!=="ok");}}
function save(){{localStorage.setItem(KEY,JSON.stringify(st));
 document.getElementById("prog").textContent=`已標記 ${{cards.filter(c=>st[c.dataset.key]?.label).length}} / ${{cards.length}}`;}}
function set(c,label){{st[c.dataset.key]={{...(st[c.dataset.key]||{{}}),label}};paint(c);save();}}
cards.forEach((c,i)=>{{paint(c);
 c.querySelectorAll("button").forEach(b=>b.onclick=()=>{{cur=i;set(c,b.dataset.v)}});
 c.querySelector("select").onchange=e=>{{st[c.dataset.key]={{...(st[c.dataset.key]||{{}}),true_cat:e.target.value,label:"wrong_type"}};paint(c);save();}};}});
const L={json.dumps([v for v, _ in LABELS])};
document.onkeydown=e=>{{if(e.target.tagName==="SELECT")return;
 if(e.key>="1"&&e.key<=String(L.length)){{set(cards[cur],L[+e.key-1]);if(cur<cards.length-1)cur++;cards[cur].scrollIntoView({{block:"center"}});}}
 if(e.key==="j"&&cur<cards.length-1){{cur++;cards[cur].scrollIntoView({{block:"center"}})}}
 if(e.key==="k"&&cur>0){{cur--;cards[cur].scrollIntoView({{block:"center"}})}}}};
document.getElementById("exp").onclick=()=>{{
 const rows=[["crop_path","category","label","true_cat"],...cards.map(c=>[c.dataset.key,c.dataset.cat,st[c.dataset.key]?.label||"",st[c.dataset.key]?.true_cat||""])];
 const a=document.createElement("a");a.href=URL.createObjectURL(new Blob(["\\ufeff"+rows.map(r=>r.join(",")).join("\\n")],{{type:"text/csv"}}));
 a.download="review_cs.csv";a.click();}};
save();
</script></html>'''
    out = os.path.join(ROOT, "review_cs.html")
    open(out, "w", encoding="utf-8").write(page)
    print(f"{len(sample)} cards ({per_cat}/category) -> {out}")


def score(path):
    regs = [r for r in load() if r["is_rep"]]
    pop = collections.Counter(r["category"] for r in regs)
    rows = [r for r in csv.DictReader(open(path, encoding="utf-8-sig")) if r["label"]]
    by = collections.defaultdict(collections.Counter)
    for r in rows:
        by[r["category"]][r["label"]] += 1
    print(f"{'category':22s} {'n':>4s} {'is_figure':>9s} {'type_ok':>8s}  errors")
    w_fig = w_ok = 0
    for cat in sorted(by, key=lambda c: -pop[c]):
        c = by[cat]; n = sum(c.values())
        fig = (c["ok"] + c["wrong_type"] + c["bad_crop"]) / n   # really a chart/diagram/table (crop quality aside)
        ok = c["ok"] / n                                         # fully correct
        w_fig += fig * pop[cat]; w_ok += ok * pop[cat]
        errs = ", ".join(f"{k}:{v}" for k, v in c.most_common() if k != "ok")
        print(f"{cat:22s} {n:4d} {fig:9.0%} {ok:8.0%}  {errs}")
    tot = sum(pop[c] for c in by)
    print(f"\nweighted by category size: is_figure {w_fig/tot:.1%}, fully correct {w_ok/tot:.1%} "
          f"({len(rows)} cards; with 20/category each rate is about ±20 pts at 95% CI)")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--per-cat", type=int, default=20)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--score")
    a = ap.parse_args()
    score(a.score) if a.score else build(a.per_cat, a.seed)
