"""phi_T: map the source's relation triples to the target type's relations (S01.4).

``apply_phi(triples, source, target)`` returns a :class:`PhiResult` with
  mapped : [(source_triple, target_triple)]   what the target can carry over
  lost   : [source_triple]                     what it cannot express (part of Loss(T))
  unmapped_predicates : predicates missing from configs/phi_map.yaml (treated as lost; a config bug)
"""
from __future__ import annotations

import functools
from dataclasses import dataclass, field

from src.common.config import load_yaml, resolve
from src.ir.triples import Triple, base

PHI_PATH = "configs/phi_map.yaml"


@functools.lru_cache(maxsize=4)
def load_phi(path: str = PHI_PATH) -> dict:
    return load_yaml(resolve(path))


@dataclass
class PhiResult:
    mapped: list[tuple[Triple, Triple]] = field(default_factory=list)
    lost: list[Triple] = field(default_factory=list)
    unmapped_predicates: set[str] = field(default_factory=set)


def phi_rules(source: str, target: str, path: str = PHI_PATH) -> dict:
    table = load_phi(path)
    try:
        return table[source][target]
    except KeyError:
        raise KeyError(f"no phi mapping for {source} -> {target} in {path}") from None


def apply_phi(triples: list[Triple], source: str, target: str, path: str = PHI_PATH) -> PhiResult:
    rules = phi_rules(source, target, path)
    res = PhiResult()
    for t in triples:
        b = base(t.p)
        if b not in rules:
            res.unmapped_predicates.add(b)
            res.lost.append(t)
            continue
        rule = rules[b]
        if rule is None:
            res.lost.append(t)
            continue
        qual = t.p[len(b):]  # "@1" or ""
        if rule.startswith("~"):
            res.mapped.append((t, Triple(t.o, rule[1:] + qual, t.s)))
        else:
            res.mapped.append((t, Triple(t.s, rule + qual, t.o)))
    return res
