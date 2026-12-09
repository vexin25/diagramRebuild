"""YAML config loading and global seeding (S00.1).

Every script takes ``--config configs/<name>.yaml``. A config may name a parent with ``extends: default.yaml``
(relative to its own folder); the child's keys override the parent's, nested dicts are merged. Command-line
overrides use dotted keys: ``--set seed=7 --set testset.per_course_max=4``.
"""
from __future__ import annotations

import argparse
import copy
import os
import random
from typing import Any

import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def _merge(base: dict, over: dict) -> dict:
    out = copy.deepcopy(base)
    for k, v in over.items():
        out[k] = _merge(out[k], v) if isinstance(v, dict) and isinstance(out.get(k), dict) else copy.deepcopy(v)
    return out


def load_yaml(path: str) -> Any:
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def load_config(path: str, overrides: list[str] | None = None) -> dict:
    path = path if os.path.isabs(path) else os.path.join(ROOT, path)
    cfg = load_yaml(path) or {}
    parent = cfg.pop("extends", None)
    if parent:
        cfg = _merge(load_config(os.path.join(os.path.dirname(path), parent)), cfg)
    for item in overrides or []:
        key, _, raw = item.partition("=")
        node = cfg
        *head, last = key.split(".")
        for k in head:
            node = node.setdefault(k, {})
        node[last] = yaml.safe_load(raw)
    cfg["_config_path"] = os.path.relpath(path, ROOT)
    return cfg


def resolve(path: str) -> str:
    """paths in configs are relative to the project root"""
    return path if os.path.isabs(path) else os.path.join(ROOT, path)


def set_seed(seed: int) -> None:
    random.seed(seed)
    os.environ["PYTHONHASHSEED"] = str(seed)
    try:
        import numpy as np
        np.random.seed(seed)
    except ImportError:
        pass
    try:
        import torch
        torch.manual_seed(seed)
        torch.cuda.manual_seed_all(seed)
    except ImportError:
        pass


def cli(description: str, default_config: str) -> tuple[argparse.Namespace, dict]:
    """standard argument parser: --config, --set; returns (args, config) with the seed already applied"""
    ap = argparse.ArgumentParser(description=description)
    ap.add_argument("--config", default=default_config)
    ap.add_argument("--set", action="append", default=[], metavar="KEY=VALUE", help="override a config key")
    args = ap.parse_args()
    cfg = load_config(args.config, args.set)
    set_seed(int(cfg.get("seed", 0)))
    return args, cfg
