"""Task 1 - structure extraction (figure -> JSON): score predictions against the test-set ground truth.

  .venv/bin/python scripts/eval_structure.py preds/<system>.jsonl [--gt testset_auto_1000_annotations.jsonl]
  .venv/bin/python scripts/eval_structure.py --selftest          # metric sanity checks (GT vs perturbed GT)

Prediction file: one JSON per line {"figure_id": "CS-A0001", "annotation": {...same schema as the GT...}}.
A figure without a prediction (or with an unparseable one) scores 0 on every metric.

Matching
  Labels are normalised (NFKC, lower case, whitespace collapsed, punctuation dropped; CJK kept) and compared with
  difflib similarity. Predicted and GT elements are paired one-to-one, greedily by highest similarity, pairs with
  similarity >= SIM (0.8) count as matches. Elements whose GT label is empty cannot be matched by text and are
  scored by position instead where the type has an order (pie slices, cycle stages); for graphs they are dropped
  on both sides together with their edges (GT count reported as n_unlabeled). Ties between equally similar
  labels (e.g. several "Yes" nodes) are broken by list order.

Structure diagrams (flowchart, architecture, cycle, hierarchy, matrix)
  node F1   : nodes (flowchart) | components + groups (architecture) | stages (cycle) | nodes (hierarchy)
              | cells matched by (row, col) and text (matrix)
  edge F1   : edges mapped through the node matching; directed edges must agree in direction
              (architecture connections with directed=false compare unordered). cycle: consecutive stages
              (closed loop) + extra_edges. matrix: n/a (cell grid has no edges) -> row/col label F1 instead.
  hierarchy : hierarchy - share of matched nodes with the correct level AND correct parent
              architecture - share of matched components/groups whose enclosing group is correct
              matrix - grid shape (rows x cols) exact match
  extra     : flowchart condition accuracy (matched edges whose GT condition is non-empty), cycle direction.
Statistical charts (bar, line, pie)
  Data points are keyed by (series, category/x). Relative error |p - g| / |g| (|g| < 1e-9: absolute error);
  a GT point with no matched prediction counts as a miss. Points pair by label; without labels bars/lines pair by
  axis position and pie slices by closest value (slice order is not canonical). within_5 / within_10 = share of GT points within
  5% / 10%; coverage = share of GT points with a matched prediction; median_rel_err over matched points only. Also category/x-label F1 and unit accuracy. Results are split by the GT's value_source
  (labeled = values printed on the chart, estimated = read off the axis by the annotator, itself noisy).
Aggregation: metrics per figure, macro-averaged per type; "all" rows average over figures of the relevant types.
"""
import argparse, collections, copy, difflib, json, os, random, re, sys, unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SIM = 0.8
STRUCT = ["flowchart", "architecture", "cycle", "matrix", "hierarchy"]
CHART = ["bar_chart", "line_chart", "pie_chart"]


def norm(s):
    s = unicodedata.normalize("NFKC", str(s)).lower()
    s = re.sub(r"[^\w\s]", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def sim(a, b):
    a, b = norm(a), norm(b)
    if not a and not b:
        return 1.0
    return difflib.SequenceMatcher(None, a, b).ratio() if a and b else 0.0


def match(g_items, p_items, key=lambda x: x, thr=SIM):
    """greedy one-to-one matching by similarity -> {g_index: p_index}"""
    # ties (e.g. several "Yes" nodes) are broken by reading order: closest list position first
    pairs = sorted(((sim(key(g), key(p)), -abs(i - j), i, j) for i, g in enumerate(g_items) for j, p in enumerate(p_items)),
                   reverse=True)
    m, used = {}, set()
    for s, _, i, j in pairs:
        if s < thr:
            break
        if i not in m and j not in used:
            m[i] = j; used.add(j)
    return m


def f1(tp, n_pred, n_gt):
    if n_pred == 0 and n_gt == 0:
        return 1.0
    return 2 * tp / (n_pred + n_gt) if n_pred + n_gt else 0.0


def multiset_tp(g_edges, p_edges):
    return sum((collections.Counter(g_edges) & collections.Counter(p_edges)).values())


# ---------------------------------------------------------------- structure diagrams
def graph_nodes(t, a):
    """-> list of (id, label, parent_id) ; parent_id = hierarchy parent / enclosing group"""
    if t == "flowchart":
        return [(n["id"], n["label"], None) for n in a.get("nodes", [])]
    if t == "hierarchy":
        par = {e["child"]: e["parent"] for e in a.get("edges", [])}
        return [(n["id"], n["label"], par.get(n["id"])) for n in a.get("nodes", [])]
    if t == "architecture":
        return ([(g["id"], g["label"], g.get("parent") or None) for g in a.get("groups", [])]
                + [(c["id"], c["label"], c.get("group") or None) for c in a.get("components", [])])
    if t == "cycle":
        return [(s["id"], s["label"], None) for s in a.get("stages", [])]


def graph_edges(t, a):
    """-> list of (src, dst, directed, condition)"""
    if t == "flowchart":
        return [(e["source"], e["target"], True, e.get("condition", "")) for e in a.get("edges", [])]
    if t == "hierarchy":
        return [(e["parent"], e["child"], True, "") for e in a.get("edges", [])]
    if t == "architecture":
        return [(e["source"], e["target"], bool(e.get("directed", True)), "") for e in a.get("connections", [])]
    if t == "cycle":
        st = [s["id"] for s in a.get("stages", [])]
        loop = [(st[i], st[(i + 1) % len(st)], True, "") for i in range(len(st))] if len(st) > 1 else []
        return loop + [(e["source"], e["target"], True, "") for e in a.get("extra_edges", [])]


def levels(nodes):
    par = {i: p for i, _, p in nodes}
    out = {}
    for i in par:
        d, x, seen = 0, i, set()
        while par.get(x) and x not in seen:
            seen.add(x); x = par[x]; d += 1
        out[i] = d
    return out


def score_graph(t, g, p):
    gn, pn = graph_nodes(t, g), graph_nodes(t, p)
    if t == "cycle":  # stages have an order -> unlabeled stages are matched by position
        lab_g = [n for n in gn if norm(n[1])]
        m = match(lab_g, pn, key=lambda n: n[1])
        idx_g = {n[0]: k for k, n in enumerate(gn)}
        gid_to_pid = {lab_g[i][0]: pn[j][0] for i, j in m.items()}
        for k, n in enumerate(gn):
            if not norm(n[1]) and k < len(pn) and pn[k][0] not in gid_to_pid.values():
                gid_to_pid[n[0]] = pn[k][0]
        unl, g_keep = 0, gn
    else:
        g_keep = [n for n in gn if norm(n[1])]
        unl = len(gn) - len(g_keep)
        pn = [n for n in pn if norm(n[1])]  # symmetric: unlabeled predicted nodes are dropped too
        m = match(g_keep, pn, key=lambda n: n[1])
        gid_to_pid = {g_keep[i][0]: pn[j][0] for i, j in m.items()}
    keep_ids = {n[0] for n in g_keep}
    p_to_g = {v: k for k, v in gid_to_pid.items()}
    tp_n = len(gid_to_pid)
    r = dict(node_f1=f1(tp_n, len(pn), len(g_keep)), node_p=tp_n / len(pn) if pn else float(not g_keep),
             node_r=tp_n / len(g_keep) if g_keep else 1.0, n_unlabeled=unl)

    def canon(e, mapping):
        s, d, directed, _ = e
        s, d = mapping.get(s, ("?", s)), mapping.get(d, ("?", d))
        return (s, d) if directed else tuple(sorted([s, d], key=str)) + ("u",)

    ge = [e for e in graph_edges(t, g) if e[0] in keep_ids and e[1] in keep_ids]
    p_ids = {n[0] for n in pn}
    pe = [e for e in graph_edges(t, p) if e[0] in p_ids and e[1] in p_ids]
    ident = {k: k for k in keep_ids}
    g_c = [canon(e, ident) for e in ge]
    p_c = [canon(e, p_to_g) for e in pe]
    if t == "architecture":  # direction of an undirected GT edge is not scored: compare unordered when GT is undirected
        und = {tuple(sorted(e[:2], key=str)) for e in g_c if len(e) == 3}
        p_c = [tuple(sorted(e[:2], key=str)) + ("u",) if tuple(sorted(e[:2], key=str)) in und else e[:2] for e in p_c]
    r["edge_f1"] = f1(multiset_tp(g_c, p_c), len(p_c), len(g_c))

    if t == "flowchart":
        pc = collections.defaultdict(list)  # (src, dst) in GT ids -> predicted conditions (parallel edges kept)
        for e in pe:
            pc[(p_to_g.get(e[0]), p_to_g.get(e[1]))].append(e[3])
        hit = n_cond = 0
        for e in ge:
            if not norm(e[3]):
                continue
            n_cond += 1
            cands = pc.get((e[0], e[1]), [])
            if cands:
                best = max(cands, key=lambda c: sim(e[3], c))
                if sim(e[3], best) >= SIM:
                    hit += 1; cands.remove(best)
        r["condition_acc"] = hit / n_cond if n_cond else None
    if t in ("hierarchy", "architecture"):
        g_unl = {n[0] for n in gn} - keep_ids
        p_unl = {n[0] for n in graph_nodes(t, p)} - p_ids
        gpar = {n[0]: "<unlabeled>" if n[2] in g_unl else n[2] for n in gn}
        ppar = {n[0]: "<unlabeled>" if n[2] in p_unl else p_to_g.get(n[2], "<unmatched>") if n[2] else None for n in pn}
        ok = [gpar[gi] == ppar[pi] for gi, pi in gid_to_pid.items()]
        if t == "hierarchy":
            gl, pl = levels(gn), levels(pn)
            ok = [o and gl[gi] == pl[pi] for o, (gi, pi) in zip(ok, gid_to_pid.items())]
        r["hierarchy_acc"] = sum(ok) / len(g_keep) if g_keep else 1.0  # unmatched GT nodes count as wrong
    if t == "cycle":
        r["direction_acc"] = float(g.get("direction") == p.get("direction")) if g.get("direction") != "unknown" else None
    return r


def score_matrix(g, p):
    gc = {(c["row"], c["col"]): c["text"] for c in g.get("cells", []) if norm(c["text"])}
    pc = {(c["row"], c["col"]): c["text"] for c in p.get("cells", []) if norm(c["text"])}
    tp = sum(1 for k, v in gc.items() if k in pc and sim(v, pc[k]) >= SIM)
    lab_g = [x for x in g.get("row_labels", []) + g.get("col_labels", []) if norm(x)]
    lab_p = [x for x in p.get("row_labels", []) + p.get("col_labels", []) if norm(x)]
    shape = lambda a: (len(a.get("row_labels", [])) or 1 + max([c["row"] for c in a.get("cells", [])], default=-1),
                       len(a.get("col_labels", [])) or 1 + max([c["col"] for c in a.get("cells", [])], default=-1))
    return dict(node_f1=f1(tp, len(pc), len(gc)), node_p=tp / len(pc) if pc else float(not gc),
                node_r=tp / len(gc) if gc else 1.0,
                label_f1=f1(len(match(lab_g, lab_p)), len(lab_p), len(lab_g)),
                hierarchy_acc=float(shape(g) == shape(p)))


# ---------------------------------------------------------------- charts
def rel_err(p, g):
    if p is None:
        return float("inf")
    return abs(p - g) / abs(g) if abs(g) > 1e-9 else abs(p - g)


def chart_points(t, a):
    """-> (points {(series, key): value}, category labels, unit)"""
    pts = {}
    if t == "bar_chart":
        cats = a.get("categories", [])
        for si, s in enumerate(a.get("series", [])):
            for ci, v in enumerate(s.get("values", [])):
                if v is not None:
                    pts[(si, s.get("name", ""), ci, cats[ci] if ci < len(cats) else "")] = v
        return pts, cats, a.get("value_axis", {}).get("unit", "")
    if t == "pie_chart":
        sl = a.get("slices", [])
        for i, s in enumerate(sl):
            if s.get("value") is not None:
                pts[(0, "", i, s.get("label", ""))] = s["value"]
        return pts, [s.get("label", "") for s in sl], a.get("unit", "")
    if t == "line_chart":
        xs = []
        for si, s in enumerate(a.get("series", [])):
            for k, q in enumerate(s.get("points", [])):
                xs.append(q.get("x", ""))
                if q.get("y") is not None:
                    pts[(si, s.get("name", ""), k, q.get("x", ""))] = q["y"]
        return pts, list(dict.fromkeys(xs)), a.get("y_axis", {}).get("unit", "")


def align_series(g_pts, p_pts):
    """series of the prediction matched to GT series by name, else by index"""
    gs = sorted({(k[0], k[1]) for k in g_pts}); ps = sorted({(k[0], k[1]) for k in p_pts})
    named = all(norm(n) for _, n in gs) and all(norm(n) for _, n in ps)
    if named:
        m = match(gs, ps, key=lambda x: x[1], thr=0.6)
        return {gs[i][0]: ps[j][0] for i, j in m.items()}
    return {i: i for i, _ in gs if i in {j for j, _ in ps}}


def score_chart(t, g, p):
    g_pts, g_cats, g_unit = chart_points(t, g)
    p_pts, p_cats, p_unit = chart_points(t, p)
    smap = align_series(g_pts, p_pts)
    errs = []
    for gs in {k[0] for k in g_pts}:
        gk = [k for k in g_pts if k[0] == gs]
        pk = [k for k in p_pts if k[0] == smap.get(gs, -1)]
        labeled = all(norm(k[3]) for k in gk) and all(norm(k[3]) for k in pk)
        if labeled:  # pair points by category / x label
            m = match(gk, pk, key=lambda k: k[3])
        elif t == "pie_chart":  # unlabeled slices have no canonical order -> pair by closest value
            pairs = sorted((rel_err(p_pts[q], g_pts[k]), i, j) for i, k in enumerate(gk) for j, q in enumerate(pk))
            m, used = {}, set()
            for _, i, j in pairs:
                if i not in m and j not in used:
                    m[i] = j; used.add(j)
        else:        # unlabeled bar categories / line x values: pair by position along the axis
            pos = {k[2]: j for j, k in enumerate(pk)}
            m = {i: pos[k[2]] for i, k in enumerate(gk) if k[2] in pos}
        errs += [rel_err(p_pts[pk[m[i]]], g_pts[k]) if i in m else float("inf") for i, k in enumerate(gk)]
    lab_g = [c for c in g_cats if norm(c)]; lab_p = [c for c in p_cats if norm(c)]
    n = len(errs); hit = sorted(e for e in errs if e != float("inf"))
    tol = 1e-9  # a value exactly 5% / 10% off counts as within
    return dict(within_5=sum(e <= 0.05 + tol for e in errs) / n if n else None,
                within_10=sum(e <= 0.10 + tol for e in errs) / n if n else None,
                coverage=len(hit) / n if n else None,
                median_rel_err=hit[len(hit) // 2] if hit else None,
                label_f1=f1(len(match(lab_g, lab_p)), len(lab_p), len(lab_g)) if lab_g or lab_p else None,
                unit_acc=float(norm(g_unit) == norm(p_unit)), n_points=n,
                value_source=g.get("value_source", ""))


def zeros(t, g):
    if t in CHART:
        n = len(chart_points(t, g)[0])
        return dict(within_5=0.0, within_10=0.0, coverage=0.0, median_rel_err=None, label_f1=0.0, unit_acc=0.0,
                    n_points=n, value_source=g.get("value_source", ""))
    r = dict(node_f1=0.0, node_p=0.0, node_r=0.0, hierarchy_acc=0.0)
    if t == "matrix":
        r["label_f1"] = 0.0
    else:
        r["edge_f1"] = 0.0
    if t == "flowchart":
        r["condition_acc"] = 0.0 if any(norm(e.get("condition", "")) for e in g["edges"]) else None
    if t in ("flowchart", "cycle"):
        r.pop("hierarchy_acc")
    if t == "cycle":
        r["direction_acc"] = 0.0 if g.get("direction") != "unknown" else None
    return r


def score(t, g, p):
    if not p:
        return zeros(t, g)
    try:
        if t in CHART:
            return score_chart(t, g, p)
        if t == "matrix":
            return score_matrix(g, p)
        return score_graph(t, g, p)
    except (KeyError, TypeError, AttributeError, IndexError):  # malformed prediction
        return zeros(t, g)


# ---------------------------------------------------------------- report
STRUCT_COLS = ["node_f1", "node_p", "node_r", "edge_f1", "hierarchy_acc", "condition_acc", "direction_acc", "label_f1"]
CHART_COLS = ["within_5", "within_10", "coverage", "median_rel_err", "label_f1", "unit_acc"]


def mean(xs):
    xs = [x for x in xs if x is not None]
    return sum(xs) / len(xs) if xs else None


def fmt(v, pct=True):
    return "  -   " if v is None else (f"{v:6.1%}" if pct else f"{v:6.3f}")


def gt_ir(r):
    """structured representation of a record: "typeir" (test sets) or "annotation" (prediction files)"""
    return r.get("typeir", r.get("annotation"))


def evaluate(gt_path, pred_path, out_json=None, quiet=False):
    gts = [json.loads(l) for l in open(gt_path, encoding="utf-8")]
    preds = {}
    if pred_path:
        for l in open(pred_path, encoding="utf-8"):
            r = json.loads(l); preds[r["figure_id"]] = gt_ir(r)
    rows = []
    for g in gts:
        r = score(g["type"], gt_ir(g), preds.get(g["figure_id"]))
        rows.append(dict(figure_id=g["figure_id"], type=g["type"], predicted=g["figure_id"] in preds, **r))
    by = collections.defaultdict(list)
    for r in rows:
        by[r["type"]].append(r)
    summary = {}
    lines = [f"{'type':13s} {'n':>4s} " + " ".join(f"{c[:10]:>10s}" for c in STRUCT_COLS)]
    for t in [x for x in STRUCT if x in by] + ["all_struct"]:
        rs = by[t] if t != "all_struct" else [r for r in rows if r["type"] in STRUCT]
        s = {c: mean(r.get(c) for r in rs) for c in STRUCT_COLS}
        summary[t] = dict(n=len(rs), **s)
        lines.append(f"{t:13s} {len(rs):4d} " + " ".join(f"{fmt(s[c]):>10s}" for c in STRUCT_COLS))
    lines.append("")
    lines.append(f"{'type':22s} {'n':>4s} {'points':>6s} " + " ".join(f"{c[:14]:>14s}" for c in CHART_COLS))
    for t in [x for x in CHART if x in by] + ["all_chart"]:
        rs0 = by[t] if t != "all_chart" else [r for r in rows if r["type"] in CHART]
        for src in ["all", "labeled", "estimated"]:
            rs = [r for r in rs0 if src == "all" or r.get("value_source") == src]
            if not rs:
                continue
            s = {c: mean(r.get(c) for r in rs) for c in CHART_COLS}
            summary[f"{t}/{src}"] = dict(n=len(rs), points=sum(r.get("n_points", 0) for r in rs), **s)
            lines.append(f"{t + ('' if src == 'all' else '  ' + src):22s} {len(rs):4d} {summary[f'{t}/{src}']['points']:6d} "
                         + " ".join(f"{fmt(s[c], c != 'median_rel_err'):>14s}" for c in CHART_COLS))
    cov = sum(r["predicted"] for r in rows)
    lines.append(f"\npredictions for {cov}/{len(rows)} figures; missing ones score 0. "
                 f"GT nodes with empty labels dropped from graph matching: {sum(r.get('n_unlabeled', 0) for r in rows)}")
    if not quiet:
        print("\n".join(lines))
    if out_json:
        json.dump(dict(summary=summary, per_figure=rows), open(out_json, "w", encoding="utf-8"), ensure_ascii=False,
                  indent=1, default=lambda x: None)
    return summary


# ---------------------------------------------------------------- self test
def perturb(t, a, rnd):
    """drop ~20% of nodes / points, add 10% noise to ~half the values, shuffle ids"""
    a = copy.deepcopy(a)
    if t in CHART:
        if t == "bar_chart":
            for s in a["series"]:
                s["values"] = [None if v is not None and rnd.random() < .2 else
                               (v * (1 + rnd.choice([0, .1])) if v is not None else v) for v in s["values"]]
        elif t == "pie_chart":
            for s in a["slices"]:
                if s["value"] is not None and rnd.random() < .5:
                    s["value"] *= 1.1
        else:
            for s in a["series"]:
                s["points"] = [dict(q, y=q["y"] * 1.1 if q["y"] is not None and rnd.random() < .5 else q["y"])
                               for q in s["points"] if rnd.random() > .2]
        return a
    if t == "matrix":
        a["cells"] = [c for c in a["cells"] if rnd.random() > .2]
        return a
    key = {"flowchart": "nodes", "hierarchy": "nodes", "architecture": "components", "cycle": "stages"}[t]
    drop = {n["id"] for n in a[key] if rnd.random() < .2}
    a[key] = [n for n in a[key] if n["id"] not in drop]
    ren = {n["id"]: f"x{k}" for k, n in enumerate(a[key] + a.get("groups", []))}
    for n in a[key] + a.get("groups", []):
        n["id"] = ren[n["id"]]
        if "group" in n:
            n["group"] = ren.get(n["group"], "")
        if "parent" in n:
            n["parent"] = ren.get(n["parent"], "")
    ek = {"flowchart": ("edges", "source", "target"), "hierarchy": ("edges", "parent", "child"),
          "architecture": ("connections", "source", "target"), "cycle": ("extra_edges", "source", "target")}[t]
    a[ek[0]] = [dict(e, **{ek[1]: ren[e[ek[1]]], ek[2]: ren[e[ek[2]]]}) for e in a[ek[0]]
                if e[ek[1]] in ren and e[ek[2]] in ren]
    return a


def selftest(gt_path):
    import tempfile
    gts = [json.loads(l) for l in open(gt_path, encoding="utf-8")]
    d = tempfile.mkdtemp()
    p_same, p_pert, p_none = (os.path.join(d, x) for x in ["same.jsonl", "pert.jsonl", "none.jsonl"])
    rnd = random.Random(0)
    with open(p_same, "w") as f1_, open(p_pert, "w") as f2_:
        for g in gts:
            f1_.write(json.dumps(dict(figure_id=g["figure_id"], annotation=gt_ir(g))) + "\n")
            f2_.write(json.dumps(dict(figure_id=g["figure_id"], annotation=perturb(g["type"], gt_ir(g), rnd))) + "\n")
    open(p_none, "w").close()
    s = evaluate(gt_path, p_same, quiet=True)
    bad = [(k, c, v) for k, row in s.items() for c, v in row.items()
           if c not in ("n", "points", "median_rel_err") and v is not None and abs(v - 1) > 1e-9]
    print("GT vs GT   : all metrics 100%" if not bad else f"GT vs GT   : NOT perfect {bad[:5]}")
    z = evaluate(gt_path, p_none, quiet=True)
    print("no preds   : all_struct node_f1 %.3f, all_chart within_5 %.3f (expect 0)"
          % (z["all_struct"]["node_f1"], z["all_chart/all"]["within_5"]))
    print("perturbed  : expect node recall ~0.8, edges lower, ~half of chart values off by 10%")
    evaluate(gt_path, p_pert)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("pred", nargs="?")
    ap.add_argument("--gt", default=os.path.join(ROOT, "testset_auto_1000_annotations.jsonl"))
    ap.add_argument("--out", help="write summary + per-figure scores as JSON")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        selftest(a.gt)
    else:
        if not a.pred:
            sys.exit("give a prediction file or --selftest")
        evaluate(a.gt, a.pred, a.out or os.path.splitext(a.pred)[0] + "_scores.json")
