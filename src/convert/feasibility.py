"""Conversion flags for (source IR, target type): infeasible ✗ / lossy (B) / needs inference (C)  (S01.1–S01.3).

    from src.convert.feasibility import judge
    r = judge(ir, "bar_chart", "pie_chart")
    r.feasible, r.lossy, r.needs, r.flag        # True, False, True, "C"
    r.need_rel   # [{"rel": "part_whole", "scope": "categories", "reason": "percent_sums_to_100 = false"}]
    r.need_attr  # ["series[0].values[3]"]

Decision procedure (each step only reads configs/rules/feasibility.yaml and configs/phi_map.yaml, so the
three flags are a function of (IR, source, target) alone):
  1. any `contradicts` check fires            -> feasible = False (flag ✗); nothing else is reported
  2. R(D) = to_triples(IR); phi_T maps it; the target's `projection` drops what its structure cannot hold
     loss_triples = phi-lost U projection-dropped        lossy = bool(loss_triples)
  3. need_rel  = relations in `requires` whose provider check is false
     need_attr = field paths returned by the `need_attr` checks
     needs = bool(need_rel or need_attr)
The old single verdict field (A/B/C, C = abstain) is gone; `flag` is only a display string derived from
the three booleans.
"""
from __future__ import annotations

import functools
import re
from dataclasses import asdict, dataclass, field

from src.common.config import load_yaml, resolve
from src.convert import graph
from src.convert.phi import PHI_PATH, apply_phi
from src.ir.triples import Triple, base, line_x_values, to_triples

RULES_PATH = "configs/rules/feasibility.yaml"


@dataclass
class FeasibilityResult:
    source: str
    target: str
    feasible: bool
    lossy: bool
    needs: bool
    loss_triples: list[dict] = field(default_factory=list)   # {s, p, o, why}
    need_attr: list[str] = field(default_factory=list)        # field paths, e.g. nodes[2].time
    need_rel: list[dict] = field(default_factory=list)        # {rel, scope, reason}
    reasons: list[str] = field(default_factory=list)

    @property
    def flag(self) -> str:
        if not self.feasible:
            return "✗"
        return {(False, False): "A", (True, False): "B", (False, True): "C", (True, True): "B+C"}[(self.lossy, self.needs)]

    def to_dict(self) -> dict:
        return asdict(self) | {"flag": self.flag}


# --------------------------------------------------------------------------------------------- helpers

_MONTHS = r"(jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*\.?"
_TIME_RE = re.compile(
    rf"^\s*((19|20)\d\d(\s*[-–/]\s*(19|20)?\d\d)?s?|'\d\d|fy\s*'?\d+|q[1-4]([\s'’-]*\d+)?|[1-4]q[\s'’-]*\d+|h[12][\s'’-]*\d+"
    rf"|{_MONTHS}([\s'’-]*\d+)?|\d{{1,2}}/\d{{1,2}}(/\d{{2,4}})?|\d{{1,2}}[.-]\d{{1,2}}[.-]\d{{2,4}}|\d{{1,2}}:\d\d|(week|wk|day|month|year|quarter)\s*\d+"
    rf"|(mon|tue|wed|thu|fri|sat|sun)[a-z]*|\d{{4}}\s*[-–]\s*\d{{2,4}}|(19|20)\d\d\s*{_MONTHS}|{_MONTHS}\s*(19|20)\d\d)\s*$",
    re.I)
_NUM_RE = re.compile(r"^\s*[-+]?[$€£¥]?\s*\d[\d,]*(\.\d+)?\s*%?\s*$")


def is_time_like(s) -> bool:
    return bool(_TIME_RE.match(str(s or "")))


def parse_number(v):
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return float(v)
    s = str(v or "").strip()
    if not _NUM_RE.match(s):
        return None
    return float(re.sub(r"[^\d.+-]", "", s))


def _nonempty(xs):
    return [x for x in xs if str(x or "").strip()]


def _share(xs, pred) -> float:
    xs = _nonempty(xs)
    return sum(1 for x in xs if pred(x)) / len(xs) if xs else 0.0


def _is_percent(ir, src) -> bool:
    if src == "bar_chart":
        ax = ir.get("value_axis") or {}
        text = f"{ax.get('unit', '')} {ax.get('label', '')}"
    elif src == "pie_chart":
        text = ir.get("unit", "")
    elif src == "table":
        cols = _table_columns(ir)
        j = cols["numeric"][0] if cols["numeric"] else None
        header = ir.get("columns", [])[j] if j is not None and j < len(ir.get("columns", [])) else ""
        cells = [r[j] for r in ir.get("rows", []) if j is not None and j < len(r)]
        text = header + " " + " ".join(str(c) for c in cells[:3])
    else:
        text = ""
    return "%" in text or "percent" in text.lower()


def _table_columns(ir) -> dict:
    """numeric columns and the category column (first non-numeric one) of a table IR"""
    rows = ir.get("rows", [])
    ncol = max([len(ir.get("columns", []))] + [len(r) for r in rows]) if rows or ir.get("columns") else 0
    share = _params()["numeric_column_share"]
    numeric, text = [], []
    for j in range(ncol):
        cells = [r[j] for r in rows if j < len(r)]
        (numeric if cells and _share(cells, lambda c: parse_number(c) is not None) >= share else text).append(j)
    return {"numeric": numeric, "category": text[0] if text else None, "text": text[1:]}


def _flow_graph(ir):
    nodes = [n["id"] for n in ir.get("nodes", [])]
    edges = [(e["source"], e["target"]) for e in ir.get("edges", [])]
    return nodes, edges


# --------------------------------------------------------------------------------------------- checks
# contradiction checks -> list of evidence strings (non-empty = ✗)
# provider checks      -> bool (True = the relation is stated in the source)
# need_attr checks     -> list of field paths

def c_terminal_without_loop(ir, src):
    nodes, edges = _flow_graph(ir)
    if graph.main_cycle(nodes, edges):
        return []
    has_in = {b for _, b in edges}
    has_out = {a for a, _ in edges}
    # only a start/end shape that really starts or ends the flow counts (the VLM sometimes marks every
    # rounded box as start_end)
    return [f"nodes[{i}] '{n.get('label', '')}' is a {'start' if n['id'] not in has_in else 'end'} node "
            "and the flow has no loop"
            for i, n in enumerate(ir.get("nodes", [])) if n.get("shape") == "start_end" and edges
            and (n["id"] not in has_in) != (n["id"] not in has_out)]


def c_dated_events(ir, src):
    return [f"events[{i}].time = {e['time']!r}" for i, e in enumerate(ir.get("events", [])) if e.get("time")]


def c_cells_not_numeric(ir, src):
    texts = [c.get("text", "") for c in ir.get("cells", [])]
    if _share(texts, lambda t: parse_number(t) is not None) >= _params()["numeric_column_share"]:
        return []
    return [f"{len(_nonempty(texts))} cells are text, not numbers"]


def c_more_than_two_sets(ir, src):
    n = len(ir.get("sets", []))
    return [f"{n} sets cannot be laid out on two axes"] if n > 2 else []


def c_sets_overlap(ir, src):
    return [f"regions[{i}] lies in {len(r['sets'])} sets and holds items" for i, r in enumerate(ir.get("regions", []))
            if len(r.get("sets", [])) >= 2 and r.get("items")]


def c_negative_values(ir, src):
    if src == "table":
        cols = _table_columns(ir)
        return [f"rows[{i}][{j}] = {r[j]}" for j in cols["numeric"][:1] for i, r in enumerate(ir.get("rows", []))
                if j < len(r) and (parse_number(r[j]) or 0) < 0]
    return [f"series[{i}].values[{j}] = {v}" for i, s in enumerate(ir.get("series", []))
            for j, v in enumerate(s.get("values", [])) if v is not None and v < 0]


def c_categories_are_time(ir, src):
    cats = ir.get("categories", [])
    share = _share(cats, is_time_like)
    return [f"{share:.0%} of categories are dates/periods (e.g. {_nonempty(cats)[0]!r})"] \
        if cats and share >= _params()["time_like_share"] else []


def _percent_sums(ir, src) -> list[float]:
    if src == "table":
        cols = _table_columns(ir)
        if not cols["numeric"]:
            return []
        j = cols["numeric"][0]
        return [sum(parse_number(r[j]) or 0 for r in ir.get("rows", []) if j < len(r))]
    return [sum(v for v in s.get("values", []) if v is not None) for s in ir.get("series", [])]


def c_percent_sum_over_100(ir, src):
    if not _is_percent(ir, src):
        return []
    lim = _params()["percent_sum_over"]
    return [f"percent values sum to {s:g} (> {lim}): several answers per respondent, not parts of one whole"
            for s in _percent_sums(ir, src) if s > lim]


def c_series_over_ordered_x(ir, src):
    scale = (ir.get("x_axis") or {}).get("scale", "")
    return [f"values run along an ordered x axis (scale={scale or 'unknown'}), they are not shares of one whole"]


def c_no_numeric_column(ir, src):
    return [] if _table_columns(ir)["numeric"] else ["no column holds numbers"]


def p_never(ir, src):
    return False


def p_has_edges(ir, src):
    return bool(ir.get("edges"))


def p_has_main_loop(ir, src):
    return bool(graph.main_cycle(*_flow_graph(ir)))


def p_has_groups(ir, src):
    return any(c.get("group") for c in ir.get("components", []))


def _top_groups(ir):
    ids = {g["id"] for g in ir.get("groups", [])}
    return [g["id"] for g in ir.get("groups", []) if not g.get("parent") or g["parent"] not in ids]


def p_has_two_layers(ir, src):
    return len(_top_groups(ir)) >= 2


def p_percent_sums_to_100(ir, src):
    if not _is_percent(ir, src):
        return False
    sums = _percent_sums(ir, src)
    tol = _params()["percent_sum_tolerance"]["estimated" if ir.get("value_source") in ("estimated", "mixed") else "labeled"]
    return bool(sums) and abs(sums[0] - 100) <= tol


def p_categories_ordered(ir, src):
    cats = ir.get("categories", [])
    return bool(cats) and (_share(cats, is_time_like) >= _params()["time_like_share"]
                           or _share(cats, lambda c: parse_number(c) is not None) == 1.0)


def p_first_column_ordered(ir, src):
    j = _table_columns(ir)["category"]
    if j is None:
        return False
    cells = [r[j] for r in ir.get("rows", []) if j < len(r)]
    return _share(cells, is_time_like) >= _params()["time_like_share"]


LABEL_FIELDS = {  # list key, text field
    "flowchart": [("nodes", "label")], "hierarchy": [("nodes", "label")], "timeline": [("events", "label")],
    "cycle": [("stages", "label")], "architecture": [("groups", "label"), ("components", "label")],
    "matrix": [("cells", "text")], "venn": [("sets", "label")], "pie_chart": [("slices", "label")],
}


def n_empty_labels(ir, src):
    out = []
    for key, fld in LABEL_FIELDS.get(src, []):
        out += [f"{key}[{i}].{fld}" for i, it in enumerate(ir.get(key, [])) if not str(it.get(fld, "")).strip()]
    if src == "bar_chart":
        out += [f"categories[{j}]" for j, c in enumerate(ir.get("categories", [])) if not str(c).strip()]
    if src in ("bar_chart", "line_chart") and len(ir.get("series", [])) > 1:
        out += [f"series[{i}].name" for i, s in enumerate(ir.get("series", [])) if not s.get("name")]
    if src == "table":
        out += [f"columns[{j}]" for j, c in enumerate(ir.get("columns", [])) if not str(c).strip()]
    return out


def n_null_values(ir, src):
    if src == "pie_chart":
        nulls = [j for j, s in enumerate(ir.get("slices", [])) if s.get("value") is None]
        if len(nulls) == 1 and _is_percent(ir, src):
            return []  # derivable: 100 - sum of the others (reported in reasons)
        return [f"slices[{j}].value" for j in nulls]
    if src == "line_chart":
        return [f"series[{i}].points[{k}].y" for i, s in enumerate(ir.get("series", []))
                for k, p in enumerate(s.get("points", [])) if p.get("y") is None]
    return [f"series[{i}].values[{j}]" for i, s in enumerate(ir.get("series", []))
            for j, v in enumerate(s.get("values", [])) if v is None]


TIME_ITEMS = {"flowchart": "nodes", "cycle": "stages", "hierarchy": "nodes", "timeline": "events"}


def n_time_for_all(ir, src):
    key = TIME_ITEMS[src]
    return [f"{key}[{i}].time" for i, it in enumerate(ir.get(key, [])) if not str(it.get("time", "")).strip()]


def n_root_label(ir, src, proj_info=None):
    """filled in by judge() from the projection: a virtual root is needed and the figure has no title"""
    info = proj_info or {}
    if info.get("needs_root") and not str(ir.get("title", "")).strip():
        return ["root.label"]
    return []


CHECKS = {name[2:]: fn for name, fn in globals().items() if callable(fn) and name[:2] in ("c_", "p_", "n_")}


# --------------------------------------------------------------------------------------------- projections
# (pairs, ir, src) -> (kept pairs, dropped [(source triple, why)], info)

def _labelled_ids(pairs):
    seen = []
    for s, _ in pairs:
        if s.p == "label" and s.s not in seen:
            seen.append(s.s)
    return seen


def _drop_edge_extras(kept, dropped, why):
    """conditions / edge labels belong to their edge: drop them with it"""
    gone = {f"{s.s}->{s.o}" for s, _ in dropped}
    keep2 = []
    for s, t in kept:
        if s.s in gone:
            dropped.append((s, why))
        else:
            keep2.append((s, t))
    return keep2


def proj_none(pairs, ir, src):
    return pairs, [], {}


def proj_linear(pairs, ir, src):
    edges = [(t.s, t.o) for _, t in pairs if t.p == "before"]
    order = graph.linearize(_labelled_ids(pairs), edges)
    pos = {n: i for i, n in enumerate(order)}
    kept, dropped, used = [], [], set()
    for s, t in pairs:
        if t.p == "before":
            ok = pos.get(t.o, -9) == pos.get(t.s, -99) + 1 and (t.s, t.o) not in used
            if ok:
                used.add((t.s, t.o))
                kept.append((s, t))
            else:
                dropped.append((s, "not_on_single_path(branch/loop)"))
        else:
            kept.append((s, t))
    return _drop_edge_extras(kept, dropped, "edge_not_on_path"), dropped, {"order": order}


def proj_cycle(pairs, ir, src):
    nodes = _labelled_ids(pairs)
    edges = [(t.s, t.o) for _, t in pairs if t.p == "next"]
    loop = graph.main_cycle(nodes, edges)
    if not loop:
        return pairs, [], {"loop": []}
    on = set(loop)
    ring = {(a, b) for a, b in zip(loop, loop[1:] + loop[:1])}
    kept, dropped = [], []
    for s, t in pairs:
        if t.p == "next" and (t.s, t.o) in ring:
            kept.append((s, t))
        elif t.p == "next" and t.s in on and t.o in on:
            kept.append((s, Triple(t.s, "link", t.o)))  # chord -> extra edge of the cycle
        elif t.p == "next":
            dropped.append((s, "edge_off_main_loop"))
        elif t.p == "label" and t.s not in on:
            dropped.append((s, "node_off_main_loop"))
        else:
            kept.append((s, t))
    return _drop_edge_extras(kept, dropped, "edge_off_main_loop"), dropped, {"loop": loop}


def _tree(pairs):
    nodes = _labelled_ids(pairs)
    for _, t in pairs:  # objects of child_of that have no label triple (e.g. venn set ids) are nodes too
        if t.p == "child_of":
            for n in (t.s, t.o):
                if n not in nodes:
                    nodes.append(n)
    cand = [(t.s, t.o) for _, t in pairs if t.p == "child_of"]
    kept_e, _, roots = graph.tree_project(nodes, cand)
    return nodes, set(kept_e), roots


def proj_tree(pairs, ir, src):
    nodes, kept_e, roots = _tree(pairs)
    kept, dropped, used = [], [], set()
    for s, t in pairs:
        if t.p == "child_of":
            if (t.s, t.o) in kept_e and (t.s, t.o) not in used:
                used.add((t.s, t.o))
                kept.append((s, t))
            else:
                dropped.append((s, "second_parent_or_loop"))
        else:
            kept.append((s, t))
    return kept, dropped, {"roots": roots, "needs_root": len(roots) > 1}


def proj_pyramid(pairs, ir, src):
    kept, dropped, info = proj_tree(pairs, ir, src)
    parent = {t.s: t.o for _, t in kept if t.p == "child_of"}
    nodes, _, _ = _tree(pairs)
    depth = graph.depths(nodes, parent)
    width = {}
    for d in depth.values():
        width[d] = width.get(d, 0) + 1
    kept2 = []
    for s, t in kept:
        if t.p == "child_of" and width[depth[t.o]] > 1:
            dropped.append((s, "parent_not_identifiable_in_level"))
        else:
            kept2.append((s, t))
    return kept2, dropped, {"levels": max(depth.values(), default=-1) + 1, "needs_root": False}


def proj_layers(pairs, ir, src):
    grouped = {t.s for _, t in pairs if t.p == "in_group"}
    groups = {g["id"] for g in ir.get("groups", [])}
    kept, dropped = [], []
    for s, t in pairs:
        if t.p == "label" and t.s not in groups and t.s not in grouped:
            dropped.append((s, "component_in_no_layer"))
        else:
            kept.append((s, t))
    return kept, dropped, {"layers": _top_groups(ir)}


def proj_star_center(pairs, ir, src):
    return pairs, [], {"needs_root": not str(ir.get("center_label", "")).strip()}


def proj_single_series(pairs, ir, src):
    kept, dropped = [], []
    for s, t in pairs:
        q = t.p.partition("@")[2]
        if (q and q != "0") or (s.s.startswith("series") and s.s != "series0"):
            dropped.append((s, "only_one_series_fits"))
        else:
            kept.append((s, t))
    return kept, dropped, {}


def proj_venn_grid(pairs, ir, src):
    return pairs, [], {}


def proj_table_numeric(pairs, ir, src, single=False):
    cols = _table_columns(ir)
    num = cols["numeric"][:1] if single else cols["numeric"]
    keep_cols = set(num) | ({cols["category"]} if cols["category"] is not None else set())
    kept, dropped = [], []
    for s, t in pairs:
        j = int(t.p.partition("@")[2]) if base(t.p) == "value" else (int(s.s[3:]) if s.s.startswith("col") else None)
        if j is None or j in keep_cols:
            kept.append((s, t))
        else:
            dropped.append((s, "text_column_not_plottable" if j not in cols["numeric"] else "only_one_series_fits"))
    return kept, dropped, {"numeric_columns": num, "category_column": cols["category"]}


PROJECTIONS = {
    "none": proj_none, "linear": proj_linear, "cycle": proj_cycle, "tree": proj_tree, "pyramid": proj_pyramid,
    "layers": proj_layers, "star_center": proj_star_center, "single_series": proj_single_series,
    "venn_grid": proj_venn_grid, "table_numeric": proj_table_numeric,
    "table_numeric_single": lambda p, ir, src: proj_table_numeric(p, ir, src, single=True),
}

REL_SCOPE = {"order": {"flowchart": "edges", "timeline": "events", "pie_chart": "slices", "bar_chart": "categories",
                       "architecture": "groups", "table": "rows"},
             "hierarchy": {"flowchart": "nodes", "architecture": "components"},
             "part_whole": {"bar_chart": "categories", "table": "rows"}}


# --------------------------------------------------------------------------------------------- main

@functools.lru_cache(maxsize=4)
def load_rules(path: str = RULES_PATH) -> dict:
    return load_yaml(resolve(path))


def _params(path: str = RULES_PATH) -> dict:
    return load_rules(path)["params"]


def pair_rule(source: str, target: str, path: str = RULES_PATH) -> dict:
    try:
        return load_rules(path)["pairs"][source][target]
    except KeyError:
        raise KeyError(f"no feasibility rule for {source} -> {target} in {path}") from None


def pairs_for(source: str, path: str = RULES_PATH) -> list[str]:
    return list(load_rules(path)["pairs"].get(source, {}))


def judge(ir: dict, source: str, target: str, rules_path: str = RULES_PATH, phi_path: str = PHI_PATH) -> FeasibilityResult:
    rule = pair_rule(source, target, rules_path)
    reasons: list[str] = []

    # 1. Pre(T)
    contra = [(name, ev) for name in rule.get("contradicts", []) for ev in CHECKS[name](ir, source)]
    if contra:
        return FeasibilityResult(source, target, feasible=False, lossy=False, needs=False,
                                 reasons=[f"✗ {name}: {ev}" for name, ev in contra])

    # 2. Loss(T)
    phi = apply_phi(to_triples(ir, source), source, target, phi_path)
    if phi.unmapped_predicates:
        raise ValueError(f"{phi_path}: {source}->{target} does not map predicates {sorted(phi.unmapped_predicates)}")
    kept, dropped, info = PROJECTIONS[rule.get("projection", "none")](phi.mapped, ir, source)
    loss = [dict(s=t.s, p=t.p, o=t.o, why=f"not_expressible:{base(t.p)}") for t in phi.lost]
    loss += [dict(s=t.s, p=t.p, o=t.o, why=why) for t, why in dropped]
    for why in sorted({x["why"] for x in loss}):
        reasons.append(f"B {why}: {sum(x['why'] == why for x in loss)} triples")

    # 3. Need(T)
    need_rel = []
    for rel, provider in (rule.get("requires") or {}).items():
        if not CHECKS[provider](ir, source):
            need_rel.append(dict(rel=rel, scope=REL_SCOPE.get(rel, {}).get(source, "items"),
                                 reason="never stated by this source type" if provider == "never" else f"{provider} = false"))
            reasons.append(f"C need_rel {rel}: " + ("never stated by this source type" if provider == "never" else f"{provider} = false"))
    need_attr = []
    for name in rule.get("need_attr", []):
        hits = n_root_label(ir, source, info) if name == "root_label" else CHECKS[name](ir, source)
        need_attr += [h for h in hits if h not in need_attr]
        if hits:
            reasons.append(f"C need_attr {name}: {len(hits)} fields")

    # information only (does not change the flags)
    if ir.get("value_source") in ("estimated", "mixed"):
        reasons.append(f"info values_{ir['value_source']}")
    if source == "pie_chart":
        nulls = [j for j, s in enumerate(ir.get("slices", [])) if s.get("value") is None]
        if len(nulls) == 1 and _is_percent(ir, source):
            reasons.append(f"info slices[{nulls[0]}].value derivable as 100 - sum(others)")

    return FeasibilityResult(source, target, feasible=True, lossy=bool(loss), needs=bool(need_rel or need_attr),
                             loss_triples=loss, need_attr=need_attr, need_rel=need_rel, reasons=reasons)


_RANK = {"A": 0, "B": 1, "C": 2, "B+C": 3}


def recommend(ir: dict, source: str) -> list[FeasibilityResult]:
    """all feasible targets for this figure, best first (A, B, C, B+C; fewer lost triples first)"""
    res = [judge(ir, source, t) for t in pairs_for(source)]
    return sorted((r for r in res if r.feasible), key=lambda r: (_RANK[r.flag], len(r.loss_triples), len(r.need_attr)))
