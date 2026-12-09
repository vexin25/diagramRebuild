"""Graph helpers used to project mapped triples onto the structure a target type allows.

All functions take node ids (str) and directed edges (a, b) and are deterministic: ties are broken by the
order in which nodes / edges appear in the IR.
"""
from __future__ import annotations

from collections import defaultdict


def linearize(nodes: list[str], edges: list[tuple[str, str]]) -> list[str]:
    """one total order that respects as many edges as possible. Topological order (Kahn); among ready nodes
    continue the chain out of the last placed node, else take the earliest in IR order. When only cycles are
    left, take the earliest unplaced node that some placed node points to (else the earliest unplaced)."""
    rank = {n: i for i, n in enumerate(nodes)}
    succ, preds = defaultdict(list), defaultdict(set)
    for a, b in edges:
        if a != b and a in rank and b in rank:
            succ[a].append(b)
            preds[b].add(a)
    placed, order = set(), []
    while len(order) < len(nodes):
        left = [n for n in nodes if n not in placed]
        ready = [n for n in left if preds[n] <= placed]
        chain = [n for n in succ.get(order[-1], []) if n in ready] if order else []
        if chain or ready:
            pick = min(chain or ready, key=rank.get)
        else:  # only cycles left: break one where the flow enters it
            entered = [n for n in left if preds[n] & placed]
            pick = min(entered or left, key=rank.get)
        order.append(pick)
        placed.add(pick)
    return order


def main_cycle(nodes: list[str], edges: list[tuple[str, str]], max_steps: int = 200_000) -> list[str]:
    """longest simple directed cycle (node list, first node not repeated); [] if the graph is acyclic"""
    succ = defaultdict(list)
    for a, b in edges:
        succ[a].append(b)
    pos = {n: i for i, n in enumerate(nodes)}
    best: list[str] = []
    steps = 0
    for start in nodes:  # cycles are enumerated from their lowest-position node only
        stack = [(start, [start])]
        while stack:
            steps += 1
            if steps > max_steps:
                return best
            node, path = stack.pop()
            for nxt in succ[node]:
                if nxt == start and len(path) >= 2 and len(path) > len(best):
                    best = list(path)
                elif nxt not in path and pos.get(nxt, -1) > pos[start]:
                    stack.append((nxt, path + [nxt]))
    return best


def tree_project(nodes: list[str], parent_edges: list[tuple[str, str]]):
    """parent_edges = (child, parent). Keep at most one parent per node (the first that does not create a
    cycle). Returns (kept_edges, dropped_edges, roots)."""
    parent: dict[str, str] = {}
    kept, dropped = [], []

    def ancestors(n):
        seen = set()
        while n in parent and n not in seen:
            seen.add(n)
            n = parent[n]
        return seen | {n}

    for child, par in parent_edges:
        if child == par or child in parent or child in ancestors(par):
            dropped.append((child, par))
        else:
            parent[child] = par
            kept.append((child, par))
    roots = [n for n in nodes if n not in parent]
    return kept, dropped, roots


def depths(nodes: list[str], parent: dict[str, str]) -> dict[str, int]:
    out = {}
    for n in nodes:
        d, cur, seen = 0, n, set()
        while cur in parent and cur not in seen:
            seen.add(cur)
            cur = parent[cur]
            d += 1
        out[n] = d
    return out
