"""Lock a test set (Phase 2.4, 2.9).

    uv run python scripts/lock_set.py tests/data/<file>.jsonl --name locked_v1

Copies the file to data/locked/<name>.jsonl (git-ignored), makes it read-only and records its SHA-256 in
data/locked/MANIFEST.json. Only `scripts/evaluate.py --locked` should read it; every such run is logged in
results/locked_access.log. If anyone looks at its errors to fix rules or the model, it becomes a dev set:
lock a new one.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import stat
import sys
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from scripts.evallib import sha256_file  # noqa: E402

LOCKED = ROOT / "data" / "locked"


def manifest() -> dict:
    p = LOCKED / "MANIFEST.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def verify(path: Path) -> str:
    """Return the set name when `path` is a locked set with an unchanged checksum, else raise."""
    path = path.resolve()
    for name, info in manifest().items():
        if (LOCKED / info["file"]).resolve() == path:
            if sha256_file(path) != info["sha256"]:
                raise SystemExit(f"locked set {name} changed on disk: checksum mismatch")
            return name
    raise SystemExit(f"{path} is not a locked set (see data/locked/MANIFEST.json)")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("source", type=Path)
    ap.add_argument("--name", required=True)
    a = ap.parse_args()
    LOCKED.mkdir(parents=True, exist_ok=True)
    m = manifest()
    if a.name in m:
        raise SystemExit(f"{a.name} already locked; choose a new name")
    dst = LOCKED / f"{a.name}.jsonl"
    shutil.copyfile(a.source, dst)
    os.chmod(dst, stat.S_IREAD)
    rows = sum(1 for x in dst.read_text(encoding="utf-8").splitlines() if x.strip())
    m[a.name] = {"file": dst.name, "sha256": sha256_file(dst), "rows": rows,
                 "locked_utc": datetime.now(UTC).isoformat(timespec="seconds"), "source": str(a.source)}
    (LOCKED / "MANIFEST.json").write_text(json.dumps(m, indent=1), encoding="utf-8")
    print(json.dumps(m[a.name]))


if __name__ == "__main__":
    main()
