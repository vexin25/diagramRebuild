"""Single-instance lock for long background jobs: a file holding the owner's pid; a stale lock (dead pid) is taken over."""
from __future__ import annotations

import os


class Lock:
    def __init__(self, path: str):
        self.path = path

    def __enter__(self):
        if os.path.exists(self.path):
            pid = int(open(self.path).read().strip() or 0)
            try:
                os.kill(pid, 0)
                raise SystemExit(f"another run is active (pid {pid}, {self.path})")
            except ProcessLookupError:
                pass  # stale lock
        os.makedirs(os.path.dirname(os.path.abspath(self.path)), exist_ok=True)
        open(self.path, "w").write(str(os.getpid()))
        return self

    def __exit__(self, *a):
        if os.path.exists(self.path):
            os.remove(self.path)
