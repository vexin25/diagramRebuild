"""Expand a TypeIR into relation triples R(D) (S01.4 needs this now; S10.2 extends it with triple F1).

Input IR = a TypeIR dict: the formal ir-1.0 format of src/ir/schema.py (``model_dump()``), or the earlier
unversioned auto_testset format (same content fields; style fields such as bar orientation sit at top level
there). ``style`` is never expanded: triples describe content only.

A triple is (subject, predicate, object), all strings. A predicate may carry a qualifier after "@"
(``value@1`` = value in series 1); :func:`base` strips it. Subjects are the IR's own ids where it has them,
otherwise positional ids (``cat3``, ``slice0``, ``c1_0`` ...). Every triple has a path back into the IR
(:func:`path_of`) so that a loss can be shown to the user.
"""
from __future__ import annotations

from typing import NamedTuple


class Triple(NamedTuple):
    s: str
    p: str
    o: str


def base(pred: str) -> str:
    return pred.split("@", 1)[0]


def _t(s, p, o) -> Triple:
    return Triple(str(s), str(p), "" if o is None else str(o))


def _num(v) -> str:
    if isinstance(v, float) and v.is_integer():
        v = int(v)
    return str(v)


def _flowchart(ir):
    out = []
    for n in ir.get("nodes", []):
        out.append(_t(n["id"], "label", n.get("label", "")))
    for e in ir.get("edges", []):
        out.append(_t(e["source"], "next", e["target"]))
        if e.get("condition"):
            out.append(_t(f"{e['source']}->{e['target']}", "condition", e["condition"]))
    return out


def _hierarchy(ir):
    out = [_t(n["id"], "label", n.get("label", "")) for n in ir.get("nodes", [])]
    out += [_t(e["child"], "child_of", e["parent"]) for e in ir.get("edges", [])]
    return out


def _timeline(ir):
    ev = ir.get("events", [])
    out = []
    for e in ev:
        out.append(_t(e["id"], "label", e.get("label", "")))
        if e.get("time"):
            out.append(_t(e["id"], "time", e["time"]))
    out += [_t(a["id"], "before", b["id"]) for a, b in zip(ev, ev[1:])]
    return out


def _cycle(ir):
    st = ir.get("stages", [])
    out = [_t(s["id"], "label", s.get("label", "")) for s in st]
    if len(st) >= 2:
        out += [_t(a["id"], "next", b["id"]) for a, b in zip(st, st[1:] + st[:1])]
    out += [_t(e["source"], "link", e["target"]) for e in ir.get("extra_edges", [])]
    if ir.get("center_label"):
        out.append(_t("center", "label", ir["center_label"]))
    return out


def _matrix(ir):
    out = []
    for ax in ("x_axis", "y_axis"):
        a = ir.get(ax) or {}
        for k in ("label", "low", "high"):
            if a.get(k):
                out.append(_t(ax, k, a[k]))
    for i, lab in enumerate(ir.get("row_labels", [])):
        if lab:
            out.append(_t(f"row{i}", "label", lab))
    for j, lab in enumerate(ir.get("col_labels", [])):
        if lab:
            out.append(_t(f"col{j}", "label", lab))
    for c in ir.get("cells", []):
        cid = f"c{c['row']}_{c['col']}"
        out += [_t(cid, "text", c.get("text", "")), _t(cid, "in_row", f"row{c['row']}"),
                _t(cid, "in_col", f"col{c['col']}")]
    return out


def _venn(ir):
    out = [_t(s["id"], "label", s.get("label", "")) for s in ir.get("sets", [])]
    for i, r in enumerate(ir.get("regions", [])):
        for k, item in enumerate(r.get("items", [])):
            iid = f"r{i}.{k}"
            out.append(_t(iid, "label", item))
            out += [_t(iid, "member_of", s) for s in r.get("sets", [])]
    return out


def _architecture(ir):
    out = []
    for g in ir.get("groups", []):
        out.append(_t(g["id"], "label", g.get("label", "")))
        if g.get("parent"):
            out.append(_t(g["id"], "sub_group_of", g["parent"]))
    for c in ir.get("components", []):
        out.append(_t(c["id"], "label", c.get("label", "")))
        if c.get("group"):
            out.append(_t(c["id"], "in_group", c["group"]))
    for e in ir.get("connections", []):
        out.append(_t(e["source"], "connects", e["target"]))
        if e.get("label"):
            out.append(_t(f"{e['source']}->{e['target']}", "label", e["label"]))
    return out


def _bar(ir):
    out = [_t(f"cat{j}", "label", c) for j, c in enumerate(ir.get("categories", []))]
    series = ir.get("series", [])
    for i, s in enumerate(series):
        if s.get("name"):
            out.append(_t(f"series{i}", "label", s["name"]))
        for j, v in enumerate(s.get("values", [])):
            if v is not None:
                out.append(_t(f"cat{j}", f"value@{i}", _num(v)))
    return out


def _pie(ir):
    out = []
    for j, s in enumerate(ir.get("slices", [])):
        out.append(_t(f"slice{j}", "label", s.get("label", "")))
        if s.get("value") is not None:
            out.append(_t(f"slice{j}", "value", _num(s["value"])))
        out.append(_t(f"slice{j}", "part_of", "whole"))
    return out


def line_x_values(ir) -> list[str]:
    xs: list[str] = []
    for s in ir.get("series", []):
        for p in s.get("points", []):
            if str(p.get("x")) not in xs:
                xs.append(str(p.get("x")))
    return xs


def _line(ir):
    xs = line_x_values(ir)
    xid = {x: f"x{k}" for k, x in enumerate(xs)}
    out = [_t(xid[x], "label", x) for x in xs]
    out += [_t(xid[a], "before", xid[b]) for a, b in zip(xs, xs[1:])]
    for i, s in enumerate(ir.get("series", [])):
        if s.get("name"):
            out.append(_t(f"series{i}", "label", s["name"]))
        for p in s.get("points", []):
            if p.get("y") is not None:
                out.append(_t(xid[str(p.get("x"))], f"value@{i}", _num(p["y"])))
    return out


def _table(ir):
    out = [_t(f"col{j}", "label", c) for j, c in enumerate(ir.get("columns", []))]
    for i, row in enumerate(ir.get("rows", [])):
        for j, v in enumerate(row):
            out.append(_t(f"row{i}", f"cell@{j}", "" if v is None else _num(v)))
    return out


EXPANDERS = {
    "flowchart": _flowchart, "hierarchy": _hierarchy, "timeline": _timeline, "cycle": _cycle, "matrix": _matrix,
    "venn": _venn, "architecture": _architecture, "bar_chart": _bar, "pie_chart": _pie, "line_chart": _line,
    "table": _table,
}


def to_triples(ir: dict, ir_type: str) -> list[Triple]:
    """R(D): every relation the IR states, in a stable order"""
    if ir_type not in EXPANDERS:
        raise KeyError(f"no triple expansion for type {ir_type!r}")
    return EXPANDERS[ir_type](ir)
