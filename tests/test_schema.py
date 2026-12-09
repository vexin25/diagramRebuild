"""S10.1 schema tests.   .venv/bin/python -m unittest discover -s tests -t ."""
import json
import unittest

from src.convert.feasibility import judge
from src.ir.schema import MODELS, SCHEMA_VERSION, from_legacy, generation_schema, validate_ir, validation_errors

V = SCHEMA_VERSION
TIMELINE = {"schema_version": V, "type": "timeline", "title": "History",
            "events": [{"id": "e1", "label": "Founded", "time": "1998"}, {"id": "e2", "label": "IPO", "time": "2004"}],
            "style": {"orientation": "horizontal"}}
VENN = {"schema_version": V, "type": "venn", "title": "",
        "sets": [{"id": "A", "label": "Desirable"}, {"id": "B", "label": "Feasible"}],
        "regions": [{"sets": ["A"], "items": []}, {"sets": ["A", "B"], "items": ["Innovation"]}]}
TABLE = {"schema_version": V, "type": "table", "title": "",
         "columns": ["Region", "Sales"], "rows": [["North", "12"], ["South", "30"]]}
ARCH = {"schema_version": V, "type": "architecture", "title": "",
        "groups": [{"id": "g1", "label": "App", "parent": ""}, {"id": "g2", "label": "UI", "parent": "g1"}],
        "components": [{"id": "c1", "label": "Web", "group": "g2"}, {"id": "c2", "label": "DB", "group": ""}],
        "connections": [{"source": "c1", "target": "c2", "label": "", "directed": True}]}


class TestValid(unittest.TestCase):
    def test_new_types_validate(self):
        for d in (TIMELINE, VENN, TABLE, ARCH):
            m = validate_ir(d)
            self.assertEqual(m.schema_version, V)
            self.assertEqual(m.model_dump(), d | {k: v for k, v in m.model_dump().items() if k not in d})

    def test_defaults_filled(self):
        m = validate_ir({"type": "timeline", "events": []})
        self.assertEqual((m.schema_version, m.title, m.style.orientation), (V, "", "unknown"))

    def test_union_dispatch(self):
        self.assertEqual(type(validate_ir(VENN)).__name__, "Venn")


class TestInvalid(unittest.TestCase):
    def bad(self, d, needle):
        errs = validation_errors(d)
        self.assertTrue(errs, d)
        self.assertTrue(any(needle in e for e in errs), errs)

    def test_venn_unknown_set(self):
        self.bad(dict(VENN, regions=[{"sets": ["Z"], "items": []}]), "unknown set id")

    def test_venn_repeated_region(self):
        self.bad(dict(VENN, regions=[{"sets": ["A", "B"]}, {"sets": ["B", "A"]}]), "repeats")

    def test_table_ragged(self):
        self.bad(dict(TABLE, rows=[["North"]]), "1 cells for 2 columns")

    def test_arch_bad_group(self):
        self.bad(dict(ARCH, components=[{"id": "c1", "label": "x", "group": "nope"}], connections=[]), "not a group id")

    def test_arch_id_overlap(self):
        self.bad(dict(ARCH, components=[{"id": "g1", "label": "x", "group": ""}], connections=[]), "both a group")

    def test_arch_dangling_connection(self):
        self.bad(dict(ARCH, connections=[{"source": "c1", "target": "zz", "directed": False}]), "not an existing id")

    def test_timeline_duplicate_id(self):
        self.bad(dict(TIMELINE, events=[{"id": "e", "label": "a", "time": ""}, {"id": "e", "label": "b", "time": ""}]),
                 "duplicate")

    def test_unknown_field_rejected(self):
        self.bad(dict(TABLE, notes="x"), "Extra inputs")

    def test_wrong_version_rejected(self):
        self.bad(dict(TABLE, schema_version="ir-0.9"), "schema_version")


class TestGenerationSchema(unittest.TestCase):
    def test_no_refs_all_required(self):
        for t in MODELS:
            s = generation_schema(t)
            txt = json.dumps(s)
            self.assertNotIn("$ref", txt, t)
            self.assertNotIn("schema_version", s["properties"], t)
            self.assertIn("title", s["properties"], t)  # the IR field, not the JSON-Schema keyword
            self.assertEqual(set(s["required"]), set(s["properties"]), t)

    def test_generated_shape_validates(self):
        out = {"title": "", "events": [{"id": "e1", "label": "x", "time": ""}], "style": {"orientation": "vertical"}}
        validate_ir(out | {"schema_version": V, "type": "timeline"})


class TestLegacyAndDownstream(unittest.TestCase):
    def test_from_legacy_moves_style(self):
        d = from_legacy("bar_chart", {"title": "", "orientation": "horizontal", "layout": "single",
                                      "category_axis": {"label": "", "unit": ""}, "value_axis": {"label": "", "unit": ""},
                                      "categories": ["a"], "series": [{"name": "", "values": [1]}], "value_source": "labeled"})
        self.assertEqual(validate_ir(d).style.orientation, "horizontal")

    def test_feasibility_reads_formal_ir(self):
        self.assertEqual(judge(validate_ir(TIMELINE).model_dump(), "timeline", "cycle").flag, "✗")  # dated events
        self.assertEqual(judge(VENN, "venn", "hierarchy").flag, "✗")  # overlap with an item
        self.assertEqual(judge(TABLE, "table", "pie_chart").flag, "C")  # part-whole not stated


if __name__ == "__main__":
    unittest.main()
