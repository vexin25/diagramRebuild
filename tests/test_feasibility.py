"""S01.1–S01.4 unit tests.   .venv/bin/python -m unittest discover -s tests -t ."""
import dataclasses
import unittest

from src.convert import graph
from src.convert.feasibility import CHECKS, FeasibilityResult, judge, load_rules, recommend
from src.convert.phi import apply_phi, load_phi
from src.ir.triples import Triple, to_triples

FLOW_LINEAR = {"title": "", "nodes": [{"id": "n1", "label": "Plan", "shape": "process"},
                                      {"id": "n2", "label": "Build", "shape": "process"},
                                      {"id": "n3", "label": "Ship", "shape": "process"}],
               "edges": [{"source": "n1", "target": "n2", "condition": ""},
                         {"source": "n2", "target": "n3", "condition": ""}]}
FLOW_BRANCH = {"title": "", "nodes": [{"id": "a", "label": "Start", "shape": "start_end"},
                                      {"id": "b", "label": "OK?", "shape": "decision"},
                                      {"id": "c", "label": "Fix", "shape": "process"},
                                      {"id": "d", "label": "End", "shape": "start_end"}],
               "edges": [{"source": "a", "target": "b", "condition": ""},
                         {"source": "b", "target": "c", "condition": "no"},
                         {"source": "c", "target": "b", "condition": ""},
                         {"source": "b", "target": "d", "condition": "yes"}]}
CYCLE = {"title": "PDCA", "center_label": "", "direction": "clockwise",
         "stages": [{"id": "s1", "label": "Plan"}, {"id": "s2", "label": "Do"},
                    {"id": "s3", "label": "Check"}, {"id": "s4", "label": "Act"}], "extra_edges": []}
HIER = {"title": "Org", "nodes": [{"id": "ceo", "label": "CEO"}, {"id": "cto", "label": "CTO"},
                                  {"id": "cfo", "label": "CFO"}, {"id": "dev", "label": "Dev"}],
        "edges": [{"parent": "ceo", "child": "cto"}, {"parent": "ceo", "child": "cfo"},
                  {"parent": "cto", "child": "dev"}]}
HIER_CHAIN = {"title": "", "nodes": [{"id": "a", "label": "Vision"}, {"id": "b", "label": "Strategy"},
                                     {"id": "c", "label": "Tactics"}],
              "edges": [{"parent": "a", "child": "b"}, {"parent": "b", "child": "c"}]}


def bar(categories, values, unit="", source="labeled", series=None):
    return {"title": "", "orientation": "vertical", "layout": "single", "category_axis": {"label": "", "unit": ""},
            "value_axis": {"label": "", "unit": unit}, "categories": categories,
            "series": series or [{"name": "", "values": values}], "value_source": source}


LINE = {"title": "", "x_axis": {"label": "year", "unit": "", "scale": "time"}, "y_axis": {"label": "", "unit": ""},
        "series": [{"name": "", "points": [{"x": "2019", "y": 3}, {"x": "2020", "y": 5}, {"x": "2021", "y": 4}]}],
        "value_source": "labeled"}
PIE = {"title": "Share", "kind": "pie", "unit": "%", "value_source": "labeled",
       "slices": [{"label": "A", "value": 50}, {"label": "B", "value": 30}, {"label": "C", "value": 20}]}


class TestResultStructure(unittest.TestCase):
    def test_fields(self):
        names = [f.name for f in dataclasses.fields(FeasibilityResult)]
        for f in ("feasible", "lossy", "needs", "loss_triples", "need_attr", "need_rel", "reasons"):
            self.assertIn(f, names)
        self.assertNotIn("verdict", names)  # the old single A/B/C field is gone

    def test_flags_follow_lists(self):
        r = judge(CYCLE, "cycle", "timeline")
        self.assertEqual(r.lossy, bool(r.loss_triples))
        self.assertEqual(r.needs, bool(r.need_attr or r.need_rel))

    def test_every_rule_names_known_checks_and_phi(self):
        rules, phi = load_rules(), load_phi()
        for src, tgts in rules["pairs"].items():
            for tgt, rule in tgts.items():
                self.assertIn(tgt, phi[src], f"{src}->{tgt} missing in phi_map")
                names = list(rule.get("contradicts", [])) + list((rule.get("requires") or {}).values()) \
                    + list(rule.get("need_attr", []))
                for n in names:
                    self.assertIn(n, CHECKS, f"{src}->{tgt}: unknown check {n}")
                self.assertTrue(set((rule.get("requires") or {})) <= set(rules["relations"]))


class TestS012InfeasibleVsNeeds(unittest.TestCase):
    def test_line_to_pie_infeasible(self):
        r = judge(LINE, "line_chart", "pie_chart")
        self.assertFalse(r.feasible)
        self.assertEqual(r.flag, "✗")

    def test_bar_to_pie_needs_part_whole(self):
        r = judge(bar(["North", "South", "East"], [12, 30, 8]), "bar_chart", "pie_chart")
        self.assertTrue(r.feasible)
        self.assertTrue(r.needs)
        self.assertEqual([x["rel"] for x in r.need_rel], ["part_whole"])
        self.assertEqual(r.flag, "C")

    def test_bar_percent_sum_100_is_a(self):
        r = judge(bar(["yes", "no", "n/a"], [55, 40, 5], unit="%"), "bar_chart", "pie_chart")
        self.assertEqual(r.flag, "A")

    def test_bar_time_categories_to_pie_infeasible(self):
        r = judge(bar(["2019", "2020", "2021"], [3, 4, 5]), "bar_chart", "pie_chart")
        self.assertEqual(r.flag, "✗")

    def test_bar_multi_response_percent_infeasible(self):
        r = judge(bar(["email", "web", "phone"], [70, 60, 40], unit="%"), "bar_chart", "pie_chart")
        self.assertEqual(r.flag, "✗")

    def test_age_ranges_are_not_time(self):
        from src.convert.feasibility import is_time_like
        self.assertFalse(is_time_like("25-34"))
        self.assertFalse(is_time_like("Under 25"))
        for s in ("2019", "Q3 2020", "1Q'13", "Jan", "March 2021", "2010-2015", "12/05", "FY21", "Week 3"):
            self.assertTrue(is_time_like(s), s)

    def test_bar_negative_to_pie_infeasible(self):
        self.assertEqual(judge(bar(["a", "b", "c"], [3, -1, 2]), "bar_chart", "pie_chart").flag, "✗")

    def test_flowchart_with_end_to_cycle_infeasible(self):
        linear_with_end = dict(FLOW_LINEAR, nodes=FLOW_LINEAR["nodes"][:2] + [
            {"id": "n3", "label": "End", "shape": "start_end"}])
        self.assertEqual(judge(linear_with_end, "flowchart", "cycle").flag, "✗")

    def test_flowchart_without_end_or_loop_to_cycle_needs_closure(self):
        r = judge(FLOW_LINEAR, "flowchart", "cycle")
        self.assertEqual(r.flag, "C")
        self.assertEqual(r.need_rel[0]["rel"], "order")

    def test_dated_timeline_to_cycle_infeasible(self):
        tl = {"title": "", "events": [{"id": "e1", "label": "Founded", "time": "1998"},
                                      {"id": "e2", "label": "IPO", "time": "2004"}]}
        self.assertEqual(judge(tl, "timeline", "cycle").flag, "✗")

    def test_venn_three_sets_to_matrix_infeasible(self):
        v = {"title": "", "sets": [{"id": "A", "label": "a"}, {"id": "B", "label": "b"}, {"id": "C", "label": "c"}],
             "regions": []}
        self.assertEqual(judge(v, "venn", "matrix").flag, "✗")

    def test_pie_to_line_needs_order(self):
        r = judge(PIE, "pie_chart", "line_chart")
        self.assertEqual(r.flag, "B+C")  # also loses part_of: a line cannot show shares of a whole
        self.assertEqual(r.need_rel[0]["rel"], "order")


class TestS013NeedSplit(unittest.TestCase):
    def test_flowchart_to_timeline_needs_time_paths(self):
        r = judge(FLOW_LINEAR, "flowchart", "timeline")
        self.assertEqual(r.need_attr, ["nodes[0].time", "nodes[1].time", "nodes[2].time"])
        self.assertEqual(r.need_rel, [])
        self.assertEqual(r.flag, "C")

    def test_null_values_and_empty_labels(self):
        r = judge(bar(["a", "", "c"], [1, None, 3]), "bar_chart", "line_chart")
        self.assertIn("categories[1]", r.need_attr)
        self.assertIn("series[0].values[1]", r.need_attr)
        self.assertIn("order", [x["rel"] for x in r.need_rel])

    def test_pie_single_null_percent_is_derivable(self):
        p = dict(PIE, slices=PIE["slices"][:2] + [{"label": "C", "value": None}])
        r = judge(p, "pie_chart", "bar_chart")
        self.assertEqual(r.flag, "A")
        self.assertTrue(any("derivable" in x for x in r.reasons))

    def test_cycle_to_timeline_is_b_and_c(self):  # plan example: B and C at the same time
        r = judge(CYCLE, "cycle", "timeline")
        self.assertEqual(r.flag, "B+C")
        self.assertEqual(len(r.loss_triples), 1)  # loop closure Act -> Plan
        self.assertEqual((r.loss_triples[0]["s"], r.loss_triples[0]["o"]), ("s4", "s1"))
        self.assertEqual(len(r.need_attr), 4)

    def test_architecture_layer_order_needs_inference(self):  # S01.5: layered stack order is now Need_rel
        arch = {"title": "", "groups": [{"id": "g1", "label": "App", "parent": ""},
                                        {"id": "g2", "label": "Data", "parent": ""}],
                "components": [{"id": "c1", "label": "UI", "group": "g1"}, {"id": "c2", "label": "DB", "group": "g2"}],
                "connections": []}
        r = judge(arch, "architecture", "layered_stack")
        self.assertEqual([x["rel"] for x in r.need_rel], ["order"])
        self.assertEqual(r.flag, "C")

    def test_root_label_needed_without_title(self):
        r = judge(dict(CYCLE, title=""), "cycle", "hierarchy")
        self.assertIn("root.label", r.need_attr)
        r2 = judge(CYCLE, "cycle", "hierarchy")  # title "PDCA" names the root
        self.assertNotIn("root.label", r2.need_attr)


class TestS014Phi(unittest.TestCase):
    def test_hierarchy_to_pyramid(self):
        r = judge(HIER_CHAIN, "hierarchy", "pyramid")
        self.assertEqual(r.flag, "A")  # one node per level: parent-child is the level order
        r = judge(HIER, "hierarchy", "pyramid")
        self.assertEqual(r.flag, "B")  # level 1 has CTO and CFO: Dev's parent cannot be read off the pyramid
        self.assertEqual([(x["s"], x["o"]) for x in r.loss_triples], [("dev", "cto")])

    def test_cycle_to_flowchart(self):
        res = apply_phi(to_triples(CYCLE, "cycle"), "cycle", "flowchart")
        self.assertEqual(res.lost, [])
        self.assertIn((Triple("s4", "next", "s1"), Triple("s4", "next", "s1")), res.mapped)
        self.assertEqual(judge(CYCLE, "cycle", "flowchart").flag, "A")

    def test_bar_to_pie(self):
        b = bar(["a", "b"], None, series=[{"name": "2023", "values": [1, 2]}, {"name": "2024", "values": [3, 4]}])
        res = apply_phi(to_triples(b, "bar_chart"), "bar_chart", "pie_chart")
        self.assertIn(Triple("cat0", "value@1", "3"), [t for _, t in res.mapped])
        r = judge(b, "bar_chart", "pie_chart")
        self.assertTrue(r.lossy)  # second series does not fit in one pie
        self.assertTrue(all(x["why"] == "only_one_series_fits" for x in r.loss_triples))

    def test_inverse_mapping(self):
        res = apply_phi(to_triples(FLOW_LINEAR, "flowchart"), "flowchart", "hierarchy")
        self.assertIn(Triple("n2", "child_of", "n1"), [t for _, t in res.mapped])

    def test_flowchart_branch_to_list_loses_branch_and_loop(self):
        r = judge(FLOW_BRANCH, "flowchart", "list")
        self.assertTrue(r.lossy)
        lost = {(x["s"], x["p"], x["o"]) for x in r.loss_triples}
        self.assertIn(("b->c", "condition", "no"), lost)  # conditions are not expressible in a list


class TestGraph(unittest.TestCase):
    def test_main_cycle(self):
        self.assertEqual(graph.main_cycle(list("abcd"), [("a", "b"), ("b", "c"), ("c", "a"), ("c", "d")]), ["a", "b", "c"])
        self.assertEqual(graph.main_cycle(list("abc"), [("a", "b"), ("b", "c")]), [])

    def test_linearize_follows_chain(self):
        self.assertEqual(graph.linearize(list("abcd"), [("a", "c"), ("c", "b"), ("b", "d")]), ["a", "c", "b", "d"])

    def test_tree_project(self):
        kept, dropped, roots = graph.tree_project(list("abc"), [("b", "a"), ("c", "a"), ("c", "b"), ("a", "c")])
        self.assertEqual(kept, [("b", "a"), ("c", "a")])
        self.assertEqual(roots, ["a"])
        self.assertEqual(len(dropped), 2)


class TestRecommend(unittest.TestCase):
    def test_line_recommends_bar_not_pie(self):
        targets = [r.target for r in recommend(LINE, "line_chart")]
        self.assertIn("bar_chart", targets)
        self.assertNotIn("pie_chart", targets)


if __name__ == "__main__":
    unittest.main()
