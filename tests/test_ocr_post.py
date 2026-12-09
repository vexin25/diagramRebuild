import unittest

from data_pipeline.chunk_index import ChunkIndex, tokenize
from data_pipeline.ocr_post import Normalizer, figure_lines, two_column_text, xy_cut

UNI = {"with": 9000, "wi": 3, "th": 20, "in": 9000, "to": 9000, "into": 3000, "ship": 300, "ping": 60, "system": 500, "first": 900, "understanding": 300, "best": 800, "of": 9000, "sector": 50, "most": 700,
       "important": 400, "shipping": 80}
BI = {"best of": 120, "most important": 90}


class NormalizerTest(unittest.TestCase):
    def setUp(self):
        self.n = Normalizer(UNI, BI, min_join_count=5, split_ratio=20)

    def test_ligature_splits_joined(self):
        self.assertEqual(self.n("Syst em overview")[0], "System overview")
        self.assertEqual(self.n("the fi rst step")[0], "the first step")
        self.assertEqual(self.n("(Underst anding)")[0], "(Understanding)")

    def test_chained_split(self):
        self.assertEqual(self.n("Se ct or")[0], "Se ct or")  # "sect" unknown in this toy vocab: nothing joined
        n = Normalizer(dict(UNI, sect=10), BI)
        self.assertEqual(n("Se ct or")[0], "Sector")

    def test_real_phrases_kept(self):
        self.assertEqual(self.n("Best of breed, most important")[0], "Best of breed, most important")
        self.assertEqual(self.n("Ship ping")[0], "Ship ping")  # p|p is not a ligature boundary

    def test_nfkc_and_spaces(self):
        t, rep = self.n("ﬁrst   step ")
        self.assertEqual((t, rep), ("first step", []))

    def test_raw_text_reported(self):
        self.assertEqual(self.n("Syst em")[1], [["Syst em", "System", "ligature"]])

    def test_plain_split(self):
        self.assertEqual(self.n("develop wi th their")[0], "develop with their")
        self.assertEqual(self.n("in to the")[0], "in to the")  # both parts are common words


class XYCutTest(unittest.TestCase):
    def test_two_columns_not_interleaved(self):
        # title across the top, then a left and a right column whose rows line up
        boxes = [[0, 0, 900, 40]] + [[0, 100 + 50 * i, 400, 130 + 50 * i] for i in range(4)] + \
                [[500, 100 + 50 * i, 900, 130 + 50 * i] for i in range(4)]
        splits = []
        order, cols = xy_cut(boxes, splits=splits)
        self.assertEqual(order, [0, 1, 2, 3, 4, 5, 6, 7, 8])
        self.assertEqual(cols, 2)
        self.assertTrue(two_column_text(boxes, splits, W=1000))

    def test_single_column_rows(self):
        boxes = [[10, 0, 300, 30], [320, 2, 600, 32], [10, 50, 600, 80]]  # one row of two boxes, then a line
        order, _ = xy_cut(boxes, min_x_gap=5.0)
        self.assertEqual(order, [0, 1, 2])


class FigureLinesTest(unittest.TestCase):
    def test_lines_inside_region(self):
        page = dict(width=1000, height=1000, lines=[
            dict(text="in", text_norm="in", conf=0.9, bbox=[110, 110, 200, 130]),
            dict(text="out", text_norm="out", conf=0.9, bbox=[600, 600, 700, 620]),
            dict(text="half", text_norm="half", conf=0.9, bbox=[280, 110, 340, 130])])
        ls = figure_lines(page, [100, 100, 300, 300], pad=10, min_overlap=0.5)
        self.assertEqual([l["text"] for l in ls], ["in", "half"])
        self.assertEqual(ls[0]["bbox_crop"], [20, 20, 110, 40])


class ChunkIndexTest(unittest.TestCase):
    def setUp(self):
        docs = {"1_001": dict(chunk_id="1_001-002", lines=["customer journey map"]),
                "1_002": dict(chunk_id="1_001-002", lines=["pricing strategy"]),
                "1_003": dict(chunk_id="1_003", lines=["customer retention 顧客關係"]),
                "2_000": dict(chunk_id="2_000", lines=["customer"])}
        nb = {"1_001": dict(chunk_id="1_001-002", rank="0", prev_id="", next_id="1_002"),
              "1_002": dict(chunk_id="1_001-002", rank="1", prev_id="1_001", next_id="1_003"),
              "1_003": dict(chunk_id="1_003", rank="2", prev_id="1_002", next_id=""),
              "2_000": dict(chunk_id="2_000", rank="0", prev_id="", next_id="")}
        self.idx = ChunkIndex(docs, nb)

    def test_tokenize_mixed(self):
        self.assertEqual(tokenize("The 顧客 map"), ["顧", "客", "顧客", "map"])

    def test_chunk_scope_and_neighbors(self):
        self.assertEqual([h["page_id"] for h in self.idx.search("customer", "1_001-002")], ["1_001"])
        hits = self.idx.search("customer", "1_001-002", include_neighbors=True)
        self.assertEqual({h["page_id"]: h["in_chunk"] for h in hits}, {"1_001": True, "1_003": False})
        self.assertEqual(len(self.idx.search("customer")), 3)

    def test_cjk_query(self):
        self.assertEqual(self.idx.search("顧客")[0]["page_id"], "1_003")


if __name__ == "__main__":
    unittest.main()
