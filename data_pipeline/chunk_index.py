"""S04.3 OCR retrieval index: BM25 over OCR pages, searchable within a chunk (segment) and its neighbour pages.

Documents are OCR pages (ocr/pages/**.json after data_pipeline.ocr_post). A page's text is the text_norm of its
lines with conf >= ocr_post.conf_tiers.index (0.6), with fragments of <= 3 characters that mix digits and letters
removed ("C9", "1E": OCR noise). Pages marked noisy_page score x chunk_index.noisy_weight. Tokens: NFKC, lowercase; Latin/digit words; a CJK
run becomes its single characters plus character bigrams, so Chinese and English mix in one index.

Library:
  idx = ChunkIndex.load(cfg)          # builds from the page JSONs, or loads the cache when it is current
  idx.search("customer journey", chunk_id="10009_049-052", include_neighbors=True, k=10)
    -> [{page_id, chunk_id, score, in_chunk, lines: [best-matching lines]}], best first
  chunk_id=None searches every indexed page. include_neighbors adds the existing page right before the chunk's first
  page and right after its last page (index/pages/neighbors.csv), when they are OCR'd.

  .venv/bin/python -m data_pipeline.chunk_index build           # check + stats -> index/ocr/bm25_testset_stats.json
  .venv/bin/python -m data_pipeline.chunk_index search "query" [--chunk 10009_049-052] [--neighbors]
"""
from __future__ import annotations

import argparse
import collections
import glob
import json
import math
import os
import re
import unicodedata

from data_pipeline.neighbors import load_neighbors
from src.common.config import load_config, resolve
from src.common.ocr_text import clean_line
from src.common.tracking import start_run

INDEX_VERSION = "bm25-2"
_LATIN = re.compile(r"[a-z0-9]+(?:['’][a-z]+)?")
_CJK = re.compile(r"[㐀-䶿一-鿿豈-﫿]+")
STOP = set("a an and are as at be by for from has have in is it its of on or that the this to was were will with".split())


def tokenize(text: str) -> list[str]:
    t = unicodedata.normalize("NFKC", text).lower()
    out = []
    for m in _CJK.finditer(t):
        run = m.group(0)
        out += list(run) + [run[i:i + 2] for i in range(len(run) - 1)]
    t = _CJK.sub(" ", t)
    out += [w for w in _LATIN.findall(t) if w not in STOP]
    return out


class ChunkIndex:
    def __init__(self, docs: dict[str, dict], neighbors: dict[str, dict], k1: float = 1.5, b: float = 0.75,
                 noisy_weight: float = 1.0):
        """docs: page_id -> {chunk_id, lines: [text_norm ...]}"""
        self.k1, self.b, self.noisy_weight = k1, b, noisy_weight
        self.docs = docs
        self.nb = neighbors
        self.tf = {p: collections.Counter(tokenize("\n".join(d["lines"]))) for p, d in docs.items()}
        self.len = {p: sum(c.values()) for p, c in self.tf.items()}
        self.avg = sum(self.len.values()) / max(1, len(self.len))
        df = collections.Counter()
        for c in self.tf.values():
            df.update(c.keys())
        n = len(docs)
        self.idf = {w: math.log(1 + (n - f + 0.5) / (f + 0.5)) for w, f in df.items()}
        self.by_chunk = collections.defaultdict(list)
        for p, d in docs.items():
            self.by_chunk[d["chunk_id"]].append(p)

    # ---------------------------------------------------------- build / cache
    @staticmethod
    def page_docs(cfg) -> dict[str, dict]:
        min_conf = cfg["ocr_post"]["conf_tiers"]["index"]
        docs = {}
        for f in sorted(glob.glob(os.path.join(resolve(cfg["ocr"]["out_dir"]), "*", "*.json"))):
            p = json.load(open(f, encoding="utf-8"))
            if "text_norm" not in p:
                raise SystemExit(f"{f} has no text_norm: run python -m data_pipeline.ocr_post first")
            order = p.get("order") or range(len(p["lines"]))
            ls = [clean_line(p["lines"][i]["text_norm"]) for i in order if p["lines"][i]["conf"] >= min_conf]
            docs[p["page_id"]] = dict(chunk_id=p["chunk_id"], noisy=bool(p.get("noisy_page")), lines=[l for l in ls if l])
        return docs

    @classmethod
    def load(cls, cfg) -> "ChunkIndex":
        """built in memory from the page JSONs (a few seconds for the test-set pages)"""
        ic = cfg["chunk_index"]
        return cls(cls.page_docs(cfg), load_neighbors(resolve(cfg["neighbors"]["out"])), ic["k1"], ic["b"],
                   ic.get("noisy_weight", 1.0))

    # ---------------------------------------------------------- search
    def chunk_pages(self, chunk_id: str) -> list[str]:
        """every existing page of the chunk (OCR'd or not), in course order"""
        if not hasattr(self, "_chunks"):
            self._chunks = collections.defaultdict(list)
            for p, r in self.nb.items():
                self._chunks[r["chunk_id"]].append((int(r["rank"]), p))
        return [p for _, p in sorted(self._chunks.get(chunk_id, []))]

    def scope(self, chunk_id: str | None, include_neighbors: bool) -> tuple[set[str], set[str]]:
        """(indexed pages of the chunk, indexed neighbour pages just outside it)"""
        if chunk_id is None:
            return set(self.docs), set()
        members = self.chunk_pages(chunk_id)
        inside = {p for p in members if p in self.docs}
        extra = set()
        if include_neighbors and members:
            for q in (self.nb[members[0]]["prev_id"], self.nb[members[-1]]["next_id"]):
                if q and q in self.docs:
                    extra.add(q)
        return inside, extra

    def score(self, q: list[str], p: str) -> float:
        tf, L = self.tf[p], self.len[p]
        s = 0.0
        for w in q:
            f = tf.get(w, 0)
            if f:
                s += self.idf.get(w, 0) * f * (self.k1 + 1) / (f + self.k1 * (1 - self.b + self.b * L / self.avg))
        return s * (self.noisy_weight if self.docs[p].get("noisy") else 1.0)

    def search(self, query: str, chunk_id: str | None = None, include_neighbors: bool = False, k: int = 10) -> list[dict]:
        q = tokenize(query)
        inside, extra = self.scope(chunk_id, include_neighbors)
        qs = set(q)
        hits = []
        for p in inside | extra:
            s = self.score(q, p)
            if s > 0:
                ranked = sorted(self.docs[p]["lines"], key=lambda l: -len(qs & set(tokenize(l))))
                hits.append(dict(page_id=p, chunk_id=self.docs[p]["chunk_id"], score=round(s, 4), in_chunk=p in inside,
                                 noisy_page=bool(self.docs[p].get("noisy")),
                                 lines=[l for l in ranked[:3] if qs & set(tokenize(l))]))
        return sorted(hits, key=lambda h: (-h["score"], h["page_id"]))[:k]


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("cmd", choices=["build", "search"])
    ap.add_argument("query", nargs="?", default="")
    ap.add_argument("--config", default="configs/ocr.yaml")
    ap.add_argument("--set", action="append", default=[])
    ap.add_argument("--chunk", default=None)
    ap.add_argument("--neighbors", action="store_true")
    ap.add_argument("-k", type=int, default=0)
    a = ap.parse_args()
    cfg = load_config(a.config, a.set)
    if a.cmd == "build":
        with start_run("chunk_index", cfg) as tr:
            idx = ChunkIndex.load(cfg)
            m = dict(noisy_pages=sum(1 for d in idx.docs.values() if d.get("noisy")), pages=len(idx.docs), chunks=len(idx.by_chunk), vocab=len(idx.idf), avg_tokens=round(idx.avg, 1),
                     empty_pages=sum(1 for v in idx.len.values() if v == 0))
            tr.log_metrics(m)
        os.makedirs(os.path.dirname(resolve(cfg["chunk_index"]["stats"])), exist_ok=True)
        json.dump(dict(version=INDEX_VERSION, min_conf=cfg["ocr_post"]["conf_tiers"]["index"],
                       noisy_weight=cfg["chunk_index"]["noisy_weight"], **m),
                  open(resolve(cfg["chunk_index"]["stats"]), "w", encoding="utf-8"), indent=1)
        print(m)
    else:
        idx = ChunkIndex.load(cfg)
        for h in idx.search(a.query, a.chunk, a.neighbors, a.k or cfg["chunk_index"]["top_k"]):
            print(json.dumps(h, ensure_ascii=False))


if __name__ == "__main__":
    main()
