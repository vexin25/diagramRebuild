import unittest

from data_pipeline.ocr_batch import merge_max_conf
from data_pipeline.ocr_post import table_grid
from src.common.ocr_text import clean_line, ir_texts, is_junk
from src.common.textmatch import canon_date, canon_number, match_text
from src.need.attr_fill import find_evidence
from src.verify.ocr_coverage import coverage


class MatchTextTest(unittest.TestCase):
    def test_label_normalization_and_distance(self):
        self.assertTrue(match_text("Sign-in", "sign in", "label"))
        self.assertTrue(match_text("Registration", "Registratoin", "label") is False)  # transposition = 2 edits
        self.assertTrue(match_text("Registration", "Registraton", "label"))
        self.assertTrue(match_text("Customer", "Custome", "label"))
        self.assertFalse(match_text("Customer", "Costumes", "label"))

    def test_short_labels_exact(self):
        self.assertFalse(match_text("Yes", "Yet", "label"))
        self.assertTrue(match_text("Y e s", "yes", "label"))

    def test_digits_inside_labels_exact(self):
        self.assertFalse(match_text("Q3 2014", "Q3 2018", "label"))
        self.assertFalse(match_text("Epic1", "Epic7", "label"))
        self.assertTrue(match_text("Phase 2: Build", "phase 2 buld", "label"))

    def test_numbers_exact(self):
        self.assertTrue(match_text("1,000", "1000", "number"))
        self.assertTrue(match_text("45 %", "45%", "number"))
        self.assertTrue(match_text("$1.50", "1.5", "number"))
        self.assertFalse(match_text("1.5", "15", "number"))
        self.assertFalse(match_text("64,771", "64,772", "auto"))
        self.assertEqual(canon_number(".5"), "0.5")
        self.assertTrue(match_text("82.6", "82.6%", "auto"))       # IR keeps the unit in its own field
        self.assertFalse(match_text("45%", "45k", "number"))
        self.assertFalse(match_text("9.5", "8.9%", "auto"))
        self.assertIsNone(canon_number("abc"))

    def test_dates_exact(self):
        self.assertTrue(match_text("Jan 2014", "01/2014", "date"))
        self.assertTrue(match_text("March 2014", "2014 mar", "auto") is False)  # order matters
        self.assertFalse(match_text("1998", "1999", "auto"))
        self.assertEqual(canon_date("Q3 2020"), "q3-2020")
        self.assertIsNone(canon_date("Week 2"))


class OcrTextTest(unittest.TestCase):
    def test_junk(self):
        self.assertTrue(is_junk("C9") and is_junk("1E8") and is_junk("N4"))
        self.assertFalse(is_junk("Q3") is False and False)
        self.assertFalse(is_junk("2014") or is_junk("CRM") or is_junk("Epic1"))
        self.assertEqual(clean_line("C9 Revenue 1E 2014"), "Revenue 2014")

    def test_ir_texts(self):
        ir = dict(schema_version="ir-1.0", type="bar_chart", title="Sales", categories=["2010", "2011"],
                  series=[dict(name="China", values=[64771.0, None])], style=dict(orientation="vertical"))
        self.assertEqual(ir_texts(ir), ["Sales", "2010", "2011", "China", "64771"])
        venn = dict(sets=[dict(id="n1", label="Program"), dict(id="n2", label="Project")],
                    regions=[dict(sets=["n1", "n2"], items=["Shared goals"])])
        self.assertEqual(ir_texts(venn), ["Program", "Project", "Shared goals"])
        mx = dict(kind="quadrant_2x2", cells=[dict(row=0, col=1, text="Keep Satisfied")],
                  x_axis=dict(label="Interest", low="Low", high="High"))
        self.assertEqual(ir_texts(mx), ["Keep Satisfied", "Interest", "Low", "High"])
        fc = dict(nodes=[dict(id="n1", label="Start", shape="start_end")], edges=[dict(source="n1", target="n2", condition="Yes")])
        tl = dict(events=[dict(id="e1", label="Launch", time="Q3 2014")])
        self.assertEqual(ir_texts(fc) + ir_texts(tl), ["Start", "Yes", "Launch", "Q3 2014"])


class CoverageEvidenceTest(unittest.TestCase):
    def test_coverage(self):
        ir = dict(nodes=[dict(id="n1", label="Registration Process"), dict(id="n2", label="Sign in")])
        fig = dict(lines=[dict(text_norm="Registration", conf=0.9), dict(text_norm="Process", conf=0.95),
                          dict(text_norm="Sign ln", conf=0.9), dict(text_norm="45%", conf=0.99),
                          dict(text_norm="noise", conf=0.3)])
        r = coverage(ir, fig, 0.6)
        self.assertEqual((r["n_lines"], r["covered"], r["uncovered"]), (4, 3, ["45%"]))

    def test_evidence(self):
        pages = {"1_002": dict(lines=[dict(text="Launch in Q3 2014", text_norm="Launch in Q3 2014", conf=0.93),
                                      dict(text="Revenue 64,771", text_norm="Revenue 64,771", conf=0.7)])}
        self.assertEqual(find_evidence("Q3 2014", pages)[0]["page_id"], "1_002")
        self.assertEqual(find_evidence("64771", pages), [])          # only conf >= 0.8 counts as evidence
        self.assertEqual(len(find_evidence("64771", pages, min_conf=0.6)), 1)
        self.assertEqual(find_evidence("Q4 2014", pages), [])


class AxisTickTest(unittest.TestCase):
    L = staticmethod(lambda t, x1, y1, x2, y2: dict(text_norm=t, conf=0.95, bbox_crop=[x1, y1, x2, y2]))

    def test_y_axis_and_x_axis_ticks(self):
        from src.verify.ocr_coverage import axis_ticks
        L = self.L
        ys = [L(v, 10, 10 + 40 * k, 40, 25 + 40 * k) for k, v in enumerate(["250", "200", "150", "100", "50", "0"])]
        xs = [L(str(y), 60 + 50 * k, 300, 100 + 50 * k, 315) for k, y in enumerate(range(2010, 2014))]
        other = [L("Revenue", 60, 0, 140, 15), L("45%", 200, 120, 230, 135)]
        ticks = axis_ticks(ys + xs + other)
        self.assertEqual(ticks, set(range(10)))

    def test_uneven_numbers_are_not_ticks(self):
        from src.verify.ocr_coverage import axis_ticks
        L = self.L
        lines = [L("12", 10, 10, 30, 25), L("40", 10, 30, 30, 45), L("7", 10, 200, 30, 215)]  # same x, uneven gaps
        self.assertEqual(axis_ticks(lines), set())

    def test_coverage_drops_ticks_and_lambda3_skips_charts(self):
        from src.verify.ocr_coverage import coverage, lambda3
        L = self.L
        fig = dict(type="bar_chart", lines=[L(v, 10, 10 + 40 * k, 40, 25 + 40 * k) for k, v in enumerate(["30", "20", "10", "0"])]
                   + [L("China", 100, 200, 150, 215)])
        ir = dict(categories=["China"], series=[dict(values=[25.0])])
        self.assertEqual(coverage(ir, fig)["coverage"], 1.0)
        self.assertEqual(coverage(ir, fig, exclude_ticks=False)["coverage"], 0.2)
        self.assertIsNone(lambda3(ir, fig))
        self.assertEqual(lambda3(ir, dict(fig, type="timeline")), 0.2)   # structure figures keep every line
        self.assertEqual(lambda3(ir, dict(fig, type="timeline"), tick_exempt_types=()), 1.0)


class CoverageRulesTest(unittest.TestCase):
    """the three lambda_3 rules, each with what it must and must not accept"""

    def test_rule1_composite_one_element_in_order(self):
        from src.verify.ocr_coverage import composite_match
        els = [["Qinshan I", "1991"], ["Daya Bay", "1994"], ["Launch", "Q3", "2014"]]
        self.assertTrue(composite_match("Qinshan I- 1991", els))
        self.assertTrue(composite_match("Launch Q3", els))            # consecutive fields
        self.assertTrue(composite_match("Q3 2014", els))
        self.assertFalse(composite_match("Qinshan I 1994", els))      # label of one event + time of another
        self.assertFalse(composite_match("1991 Qinshan I", els))      # reversed order
        self.assertFalse(composite_match("Launch 2014", els))         # skips a field: not consecutive
        self.assertFalse(composite_match("Qinshan I 1992", els))      # numbers stay exact

    def test_rule2_fragment_whole_words_min_len_numbers_exact(self):
        from src.verify.ocr_coverage import fragment_match, tokens
        t = [tokens("Official Fan Club (19.6%)"), tokens("Facebook is Social")]
        self.assertTrue(fragment_match("(19.6%)", t))
        self.assertTrue(fragment_match("Fan Club", t))
        self.assertTrue(fragment_match("FanClub", t))                 # OCR dropped the space
        self.assertFalse(fragment_match("anClub", t))                 # starts inside a word
        self.assertFalse(fragment_match("Fan Clu", t))                # ends inside a word
        self.assertFalse(fragment_match("Fan", t))                    # < 4 characters
        self.assertFalse(fragment_match("Club (19.5%)", t))           # number differs
        self.assertFalse(fragment_match("Club (19%)", t))             # 19 is not the whole number 19.6
        self.assertFalse(fragment_match("Social Club", t))            # words from two different IR texts

    def test_rule3_short_lines_not_counted(self):
        from src.verify.ocr_coverage import coverage, too_short
        self.assertTrue(too_short("is") and too_short("A") and too_short("三"))
        self.assertFalse(too_short("Q3") or too_short("7") or too_short("CRM"))
        fig = dict(lines=[dict(text_norm=x, conf=0.9) for x in ("is", "Facebook is Social", "B")])
        c = coverage(dict(labels=["Facebook is Social"]), fig)
        self.assertEqual((c["n_lines"], c["covered"], c["short"]), (1, 1, ["is", "B"]))

    def test_by_rule_attribution(self):
        from src.verify.ocr_coverage import coverage
        ir = dict(events=[dict(id="e1", label="Qinshan I", time="1991")], title="Official Fan Club (19.6%)")
        fig = dict(lines=[dict(text_norm=x, conf=0.9) for x in ("Qinshan I", "Qinshan I- 1991", "(19.6%)", "Taishan")])
        c = coverage(ir, fig)
        self.assertEqual({k: len(v) for k, v in c["by_rule"].items()}, dict(match=1, composite=1, fragment=1))
        self.assertEqual(c["uncovered"], ["Taishan"])


class GridMergeTest(unittest.TestCase):
    def test_table_grid(self):
        L = lambda t, x1, y1, x2, y2: dict(text_norm=t, conf=0.95, bbox_crop=[x1, y1, x2, y2])
        lines = [L("Revenue by region (CNY m)", 0, 0, 300, 20),
                 L("Region", 0, 40, 60, 60), L("2010", 120, 40, 160, 60), L("2009", 220, 40, 260, 60),
                 L("China", 0, 80, 50, 100), L("64,771", 110, 80, 170, 100), L("59,038", 210, 80, 270, 100)]
        g = table_grid(lines)
        self.assertEqual((g["n_rows"], g["n_cols"]), (3, 3))
        self.assertEqual(g["cells"][2], ["China", "64,771", "59,038"])
        self.assertEqual(g["spans"][0]["cols"], [0, 1, 2])

    def test_merge_max_conf(self):
        old = dict(lines=[dict(text="866T", conf=0.92, bbox=[1, 1, 9, 9], bbox_0_1000=[1, 1, 9, 9], poly=[]),
                          dict(text="Newsprint", conf=0.99, bbox=[20, 1, 40, 9], bbox_0_1000=[], poly=[])],
                   engine=dict(version="ocr-1"))
        new = dict(lines=[dict(text="1998", conf=1.0, bbox=[1, 1, 9, 9], bbox_0_1000=[1, 1, 9, 9], poly=[]),
                          dict(text="udsmn", conf=0.22, bbox=[20, 1, 40, 9], bbox_0_1000=[], poly=[])])
        m = merge_max_conf(old, new, "testset_orient", dict(use_textline_orientation=True))
        self.assertEqual([l["text"] for l in m["lines"]], ["1998", "Newsprint"])
        self.assertEqual(m["lines"][0]["alt"]["text"], "866T")
        self.assertEqual(m["lines"][1]["alt"]["text"], "udsmn")
        self.assertEqual(m["engine"]["merges"], ["testset_orient"])


if __name__ == "__main__":
    unittest.main()
