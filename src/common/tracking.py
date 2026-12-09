"""Experiment record (S00.1).

``with start_run("sample_testset", cfg) as run: run.log_metrics({...}, step=k); run.log_artifact(path)``
Scripts only call start_run / log_metrics / log_artifact, so switching backend is a config change.

Backend from ``cfg["tracking"]["backend"]``:
  - ``mlflow``: used when the package is installed (``pip install mlflow``); otherwise falls back to ``local``.
  - ``local`` : ``runs/<UTC time>_<name>/`` with config.yaml (the fully resolved config), meta.json
                (git commit, dirty flag, command line), metrics.json (latest), metrics.jsonl (history with step)
                and copies of the artifacts.
Both record the resolved config and the git commit, which is what makes a result reproducible.
"""
from __future__ import annotations

import contextlib
import datetime as dt
import json
import os
import shutil
import subprocess
import sys

import yaml

from .config import ROOT, resolve


def _git(*args: str) -> str:
    try:
        return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, timeout=10).stdout.strip()
    except Exception:
        return ""


class _LocalRun:
    def __init__(self, name: str, cfg: dict, root: str):
        stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        self.dir = os.path.join(resolve(root), f"{stamp}_{name}")
        os.makedirs(self.dir, exist_ok=True)
        self.metrics: dict = {}
        with open(os.path.join(self.dir, "config.yaml"), "w", encoding="utf-8") as f:
            yaml.safe_dump(cfg, f, allow_unicode=True, sort_keys=False)
        meta = {"name": name, "started": stamp, "git_commit": _git("rev-parse", "HEAD"),
                "git_dirty": bool(_git("status", "--porcelain")), "argv": sys.argv}
        json.dump(meta, open(os.path.join(self.dir, "meta.json"), "w"), indent=2)

    def log_metrics(self, metrics: dict, step: int | None = None) -> None:
        """metrics.json = latest value of every metric; metrics.jsonl = history (one line per call)"""
        self.metrics.update(metrics)
        json.dump(self.metrics, open(os.path.join(self.dir, "metrics.json"), "w"), indent=2, ensure_ascii=False)
        with open(os.path.join(self.dir, "metrics.jsonl"), "a", encoding="utf-8") as f:
            f.write(json.dumps({"time": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "step": step,
                                **metrics}, ensure_ascii=False) + "\n")

    def log_artifact(self, path: str) -> None:
        if os.path.isfile(path):
            shutil.copy2(path, self.dir)

    def close(self) -> None:
        pass


class _MlflowRun:
    def __init__(self, name: str, cfg: dict, mlflow):
        self.m = mlflow
        mlflow.set_experiment(cfg.get("tracking", {}).get("experiment", "diagramRebuild"))
        self.run = mlflow.start_run(run_name=name)
        flat = {}

        def walk(d, pre=""):
            for k, v in d.items():
                (walk(v, f"{pre}{k}.") if isinstance(v, dict) else flat.__setitem__(f"{pre}{k}", str(v)[:500]))
        walk(cfg)
        mlflow.log_params(flat)
        mlflow.set_tag("git_commit", _git("rev-parse", "HEAD"))
        mlflow.log_dict(cfg, "config.yaml")
        self.dir = None

    def log_metrics(self, metrics: dict, step: int | None = None) -> None:
        self.m.log_metrics({k: float(v) for k, v in metrics.items() if isinstance(v, (int, float))}, step=step)

    def log_artifact(self, path: str) -> None:
        if os.path.isfile(path):
            self.m.log_artifact(path)

    def close(self) -> None:
        self.m.end_run()


@contextlib.contextmanager
def start_run(name: str, cfg: dict):
    tr = cfg.get("tracking", {})
    run = None
    if tr.get("backend") == "mlflow":
        try:
            import mlflow
            run = _MlflowRun(name, cfg, mlflow)
        except ImportError:
            print("[tracking] mlflow not installed, using local run folder", file=sys.stderr)
    if run is None:
        run = _LocalRun(name, cfg, tr.get("dir", "runs"))
    try:
        yield run
    finally:
        run.close()
