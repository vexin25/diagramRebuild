"""TypeIR formal schema, version ir-1.0 (S10.1).

One Pydantic model per project type, joined in a discriminated union on ``type``:

    from src.ir.schema import validate_ir, generation_schema, SCHEMA_VERSION
    ir = validate_ir({"schema_version": "ir-1.0", "type": "timeline", "title": "", "events": [...]})
    ir.model_dump()                       # plain dict, accepted by src/ir/triples.py and src/convert/feasibility.py

Layers
  content : what the figure says (labels, relations, values). Everything conversions and evaluation read.
  style   : how it was drawn, as observed (orientation, direction, donut vs pie, header shading ...).
            Never used to decide conversion flags; kept so a re-render can stay close to the original.
Every model also checks referential integrity (unique ids, edges pointing at existing ids, grid bounds):
an IR that fails is not stored (prelabel retries once, then records annotation_failed).

Types new in ir-1.0: timeline, venn, table, and architecture as a formal model (its fields are those of the
earlier JSON schema). The other seven keep the fields of scripts/auto_testset.py SCHEMAS, with pure style
fields moved to ``style`` (bar orientation, cycle direction, pie kind); :func:`from_legacy` converts.

``generation_schema(type)`` is the JSON Schema handed to the VLM (Ollama ``format``): content + style, without
schema_version / type (filled in by code), every property required, no $ref. ``export_json_schema()`` writes the
full union for XGrammar and the annotation UI (S06.2).
"""
from __future__ import annotations

import copy
import json
from typing import Annotated, Literal, Union

from pydantic import BaseModel, ConfigDict, Field, TypeAdapter, model_validator

SCHEMA_VERSION = "ir-1.0"


class _M(BaseModel):
    model_config = ConfigDict(extra="forbid")


def _unique(ids, what, errs):
    seen = set()
    for i in ids:
        if i in seen:
            errs.append(f"duplicate {what} id {i!r}")
        seen.add(i)
    return seen


def _refs(items, keys, valid, what, errs):
    for x in items:
        for k in keys:
            v = getattr(x, k)
            if v not in valid:
                errs.append(f"{what}.{k}={v!r} is not an existing id")


def _raise(errs):
    if errs:
        raise ValueError("; ".join(errs))


class _IR(_M):
    schema_version: Literal["ir-1.0"] = SCHEMA_VERSION
    title: str = Field("", description="the figure's own title, empty if none")


# ----------------------------------------------------------------------------------------------- structure

class FlowNode(_M):
    id: str
    label: str
    shape: Literal["start_end", "process", "decision", "input_output", "data", "subprocess", "connector", "other"]


class FlowEdge(_M):
    source: str
    target: str
    condition: str = Field("", description="label on the arrow, e.g. Yes / No; empty if none")


class Flowchart(_IR):
    type: Literal["flowchart"] = "flowchart"
    nodes: list[FlowNode]
    edges: list[FlowEdge]

    @model_validator(mode="after")
    def _check(self):
        e = []
        v = _unique([n.id for n in self.nodes], "node", e)
        _refs(self.edges, ["source", "target"], v, "edge", e)
        _raise(e)
        return self


class HierNode(_M):
    id: str
    label: str


class HierEdge(_M):
    parent: str
    child: str


class Hierarchy(_IR):
    type: Literal["hierarchy"] = "hierarchy"
    nodes: list[HierNode]
    edges: list[HierEdge]

    @model_validator(mode="after")
    def _check(self):
        e = []
        v = _unique([n.id for n in self.nodes], "node", e)
        _refs(self.edges, ["parent", "child"], v, "edge", e)
        parents: dict[str, str] = {}
        for x in self.edges:
            if x.child in parents:
                e.append(f"node {x.child!r} has more than one parent")
            parents[x.child] = x.parent
        for n in v:  # walk up: a cycle never reaches a root
            seen, cur = set(), n
            while cur in parents and cur not in seen:
                seen.add(cur)
                cur = parents[cur]
            if cur in seen:
                e.append("cycle in hierarchy")
                break
        _raise(e)
        return self


class TimelineEvent(_M):
    id: str
    label: str = Field(description="what happens at this point")
    time: str = Field(description="date / period exactly as printed (e.g. 1998, Q3 2020, Week 2); empty if none")


class TimelineStyle(_M):
    orientation: Literal["horizontal", "vertical", "unknown"] = "unknown"


class Timeline(_IR):
    """events in time order as drawn (left->right or top->bottom)"""
    type: Literal["timeline"] = "timeline"
    events: list[TimelineEvent]
    style: TimelineStyle = TimelineStyle()

    @model_validator(mode="after")
    def _check(self):
        e = []
        _unique([x.id for x in self.events], "event", e)
        _raise(e)
        return self


class CycleStage(_M):
    id: str
    label: str


class CycleEdge(_M):
    source: str
    target: str
    label: str = ""


class CycleStyle(_M):
    direction: Literal["clockwise", "counterclockwise", "unknown"] = "unknown"


class Cycle(_IR):
    """stages in loop order; the last stage leads back to the first"""
    type: Literal["cycle"] = "cycle"
    center_label: str = Field("", description="text in the middle of the cycle, empty if none")
    stages: list[CycleStage]
    extra_edges: list[CycleEdge] = Field(default_factory=list, description="arrows that are not part of the main loop")
    style: CycleStyle = CycleStyle()

    @model_validator(mode="after")
    def _check(self):
        e = []
        v = _unique([s.id for s in self.stages], "stage", e)
        _refs(self.extra_edges, ["source", "target"], v, "extra_edge", e)
        _raise(e)
        return self


class Axis2(_M):
    label: str = ""
    low: str = ""
    high: str = ""


class MatrixCell(_M):
    row: int = Field(ge=0)
    col: int = Field(ge=0)
    text: str


class Matrix(_IR):
    type: Literal["matrix"] = "matrix"
    kind: Literal["quadrant_2x2", "comparison_grid", "other_grid"]
    x_axis: Axis2 = Axis2()
    y_axis: Axis2 = Axis2()
    row_labels: list[str] = Field(description="top to bottom, empty string for unlabeled rows")
    col_labels: list[str] = Field(description="left to right, empty string for unlabeled columns")
    cells: list[MatrixCell]

    @model_validator(mode="after")
    def _check(self):
        e = []
        R = len(self.row_labels) or 1 + max((c.row for c in self.cells), default=-1)
        C = len(self.col_labels) or 1 + max((c.col for c in self.cells), default=-1)
        for c in self.cells:
            if c.row >= R or c.col >= C:
                e.append(f"cell ({c.row},{c.col}) outside the {R}x{C} grid")
        if len({(c.row, c.col) for c in self.cells}) != len(self.cells):
            e.append("duplicate cell positions")
        _raise(e)
        return self


class VennSet(_M):
    id: str
    label: str


class VennRegion(_M):
    sets: list[str] = Field(min_length=1, description="ids of every set this region lies inside")
    items: list[str] = Field(default_factory=list, description="text written inside the region")


class Venn(_IR):
    """regions = the distinct areas; a region inside sets A and B (and no other) has sets [A, B]"""
    type: Literal["venn"] = "venn"
    sets: list[VennSet]
    regions: list[VennRegion]

    @model_validator(mode="after")
    def _check(self):
        e = []
        v = _unique([s.id for s in self.sets], "set", e)
        combos = set()
        for i, r in enumerate(self.regions):
            for s in r.sets:
                if s not in v:
                    e.append(f"regions[{i}].sets has unknown set id {s!r}")
            key = frozenset(r.sets)
            if key in combos:
                e.append(f"regions[{i}] repeats the set combination {sorted(key)}")
            combos.add(key)
        _raise(e)
        return self


class ArchGroup(_M):
    id: str
    label: str
    parent: str = Field("", description="id of the enclosing group, empty if top level")


class ArchComponent(_M):
    id: str
    label: str
    group: str = Field("", description="id of the innermost enclosing group, empty if none")


class ArchConnection(_M):
    source: str
    target: str
    label: str = ""
    directed: bool = Field(description="true if the line has an arrowhead")


class Architecture(_IR):
    """components = labeled boxes/modules; groups = enclosing containers, layers or tiers"""
    type: Literal["architecture"] = "architecture"
    groups: list[ArchGroup]
    components: list[ArchComponent]
    connections: list[ArchConnection]

    @model_validator(mode="after")
    def _check(self):
        e = []
        g = _unique([x.id for x in self.groups], "group", e)
        c = _unique([x.id for x in self.components], "component", e)
        if g & c:
            e.append(f"ids used for both a group and a component: {sorted(g & c)}")
        for x in self.groups:
            if x.parent and x.parent not in g:
                e.append(f"group {x.id!r} parent {x.parent!r} is not a group id")
        for x in self.components:
            if x.group and x.group not in g:
                e.append(f"component {x.id!r} group {x.group!r} is not a group id")
        _refs(self.connections, ["source", "target"], g | c, "connection", e)
        parent = {x.id: x.parent for x in self.groups if x.parent}
        for n in g:
            seen, cur = set(), n
            while cur in parent and cur not in seen:
                seen.add(cur)
                cur = parent[cur]
            if cur in seen:
                e.append("groups nest in a cycle")
                break
        _raise(e)
        return self


# ----------------------------------------------------------------------------------------------- statistics

ValueSource = Literal["labeled", "estimated", "mixed"]


class Axis(_M):
    label: str = ""
    unit: str = ""


class BarSeries(_M):
    name: str = ""
    values: list[float | None] = Field(description="aligned with categories; null if the bar is absent or unreadable")


class BarStyle(_M):
    orientation: Literal["vertical", "horizontal"] = "vertical"


class BarChart(_IR):
    type: Literal["bar_chart"] = "bar_chart"
    layout: Literal["single", "grouped", "stacked"]
    category_axis: Axis = Axis()
    value_axis: Axis = Axis()
    categories: list[str]
    series: list[BarSeries] = Field(min_length=1)
    value_source: ValueSource
    style: BarStyle = BarStyle()

    @model_validator(mode="after")
    def _check(self):
        k = len(self.categories)
        _raise([f"series {s.name!r} has {len(s.values)} values for {k} categories" for s in self.series if len(s.values) != k])
        return self


class LinePoint(_M):
    x: str = Field(description="x as printed on the axis")
    y: float | None


class LineSeries(_M):
    name: str = ""
    points: list[LinePoint]


class LineXAxis(_M):
    label: str = ""
    unit: str = ""
    scale: Literal["numeric", "time", "categorical"]


class LineChart(_IR):
    type: Literal["line_chart"] = "line_chart"
    x_axis: LineXAxis
    y_axis: Axis = Axis()
    series: list[LineSeries] = Field(min_length=1)
    value_source: ValueSource


class PieSlice(_M):
    label: str
    value: float | None


class PieStyle(_M):
    kind: Literal["pie", "donut"] = "pie"


class PieChart(_IR):
    """slices clockwise from the top"""
    type: Literal["pie_chart"] = "pie_chart"
    unit: str = Field("", description='e.g. "%"; empty for absolute values without unit')
    slices: list[PieSlice]
    value_source: ValueSource
    style: PieStyle = PieStyle()

    @model_validator(mode="after")
    def _check(self):
        vals = [s.value for s in self.slices if s.value is not None]
        if self.unit.strip() == "%" and len(vals) == len(self.slices) and vals and abs(sum(vals) - 100) > 5:
            raise ValueError(f"percent slices sum to {sum(vals):g}, not ~100")
        return self


class TableStyle(_M):
    header_row: bool = Field(True, description="the first row is a header (stored in columns)")


class Table(_IR):
    """cells as printed (strings); columns = header texts, empty string for an unlabeled column"""
    type: Literal["table"] = "table"
    columns: list[str]
    rows: list[list[str]]
    style: TableStyle = TableStyle()

    @model_validator(mode="after")
    def _check(self):
        n = len(self.columns)
        _raise([f"rows[{i}] has {len(r)} cells for {n} columns" for i, r in enumerate(self.rows) if n and len(r) != n])
        return self


MODELS: dict[str, type[_IR]] = {m.model_fields["type"].default: m for m in (
    Flowchart, Hierarchy, Timeline, Cycle, Matrix, Venn, Architecture, BarChart, LineChart, PieChart, Table)}
TypeIR = Annotated[Union[tuple(MODELS.values())], Field(discriminator="type")]
_ADAPTER = TypeAdapter(TypeIR)


def validate_ir(data: dict) -> _IR:
    """raises pydantic.ValidationError (structure or integrity) on a bad IR"""
    return _ADAPTER.validate_python(data)


def validation_errors(data: dict) -> list[str]:
    try:
        validate_ir(data)
        return []
    except Exception as ex:  # pydantic.ValidationError
        errs = getattr(ex, "errors", None)
        if callable(errs):
            return [f"{'.'.join(map(str, x['loc']))}: {x['msg']}" for x in errs()]
        return [str(ex)]


# ----------------------------------------------------------------------------------------------- JSON Schema

def _inline(node, defs):
    if isinstance(node, dict):
        if "$ref" in node:
            return _inline(copy.deepcopy(defs[node["$ref"].split("/")[-1]]), defs)
        out = {}
        for k, v in node.items():
            if k == "properties":  # keys here are field names (one is literally "title"), not keywords
                out[k] = {name: _inline(sub, defs) for name, sub in v.items()}
            elif k not in ("$defs", "title", "default"):
                out[k] = _inline(v, defs)
        return out
    if isinstance(node, list):
        return [_inline(x, defs) for x in node]
    return node


def _all_required(node):
    if isinstance(node, dict):
        if node.get("type") == "object" and "properties" in node:
            node["required"] = list(node["properties"])
            node["additionalProperties"] = False
        for v in node.values():
            _all_required(v)
    elif isinstance(node, list):
        for v in node:
            _all_required(v)
    return node


def generation_schema(ir_type: str) -> dict:
    """JSON Schema for constrained decoding: no $ref, every property required, no schema_version / type"""
    full = MODELS[ir_type].model_json_schema()
    s = _inline(full, full.get("$defs", {}))
    for k in ("schema_version", "type"):
        s["properties"].pop(k, None)
    return _all_required(s)


def export_json_schema(path: str) -> None:
    schema = _ADAPTER.json_schema()
    schema["$id"] = f"typeir/{SCHEMA_VERSION}"
    schema["description"] = f"TypeIR {SCHEMA_VERSION} (src/ir/schema.py)"
    with open(path, "w", encoding="utf-8") as f:
        json.dump(schema, f, ensure_ascii=False, indent=1)


# ----------------------------------------------------------------------------------------------- legacy

def from_legacy(ir_type: str, legacy: dict) -> dict:
    """earlier auto_testset TypeIR (no version) -> ir-1.0 dict (not yet validated)"""
    d = copy.deepcopy(legacy)
    d["schema_version"], d["type"] = SCHEMA_VERSION, ir_type
    if ir_type == "bar_chart" and "orientation" in d:
        d["style"] = {"orientation": d.pop("orientation")}
    elif ir_type == "cycle" and "direction" in d:
        d["style"] = {"direction": d.pop("direction")}
    elif ir_type == "pie_chart" and "kind" in d:
        d["style"] = {"kind": d.pop("kind")}
    return d


if __name__ == "__main__":
    import os
    import sys
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join("configs", "schema", f"typeir_{SCHEMA_VERSION}.schema.json")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    export_json_schema(out)
    print("->", out)
