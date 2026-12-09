import json
import os
import tempfile
import unittest

from data_pipeline.neighbors import build, neighbours_of


class NeighborsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        d = self.tmp.name
        self.img = os.path.join(d, "img")
        os.makedirs(self.img)
        # course 7 skips page 2 and 3; course 12 has one page; numeric (not string) order: 9 before 10
        for n in ["7_000", "7_001", "7_004", "7_010", "7_009", "12_005"]:
            open(os.path.join(self.img, n + ".jpg"), "w").close()
        self.seg = os.path.join(d, "segments.jsonl")
        with open(self.seg, "w") as f:
            f.write(json.dumps(dict(segment_id="7_000-004", slide_paths=["x/7_000.jpg", "x/7_001.jpg", "x/7_004.jpg"])) + "\n")
            f.write(json.dumps(dict(segment_id="7_009-010", slide_paths=["x/7_009.jpg", "x/7_010.jpg"])) + "\n")
            f.write(json.dumps(dict(segment_id="12_005", slide_paths=["x/12_005.jpg"])) + "\n")
        self.nb = {r["page_id"]: r for r in build(self.img, self.seg)}

    def tearDown(self):
        self.tmp.cleanup()

    def test_prev_next_follow_existing_files(self):
        r = self.nb["7_004"]
        self.assertEqual((r["prev_id"], r["next_id"], r["chunk_id"], r["gap_before"]), ("7_001", "7_009", "7_000-004", 2))
        self.assertEqual(self.nb["7_009"]["next_id"], "7_010")
        self.assertEqual(self.nb["7_000"]["prev_id"], "")
        self.assertEqual(self.nb["7_010"]["next_id"], "")

    def test_single_page_course(self):
        r = self.nb["12_005"]
        self.assertEqual((r["prev_id"], r["next_id"], r["rank"]), ("", "", 0))

    def test_neighbours_of(self):
        self.assertEqual(neighbours_of(self.nb, "7_004", 1), ["7_001", "7_004", "7_009"])
        self.assertEqual(neighbours_of(self.nb, "7_000", 2), ["7_000", "7_001", "7_004"])
        self.assertEqual(neighbours_of(self.nb, "12_005", 1), ["12_005"])


if __name__ == "__main__":
    unittest.main()
