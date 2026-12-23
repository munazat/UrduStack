"""Record what the current code says for the F1 cases and the sample set.

Writes one JSON line per (case, layer) to results/baseline/, plus a provenance header.
Never overwrites: the file name holds the UTC time and the git commit.

Usage:
    uv run python scripts/baseline_probe.py            # rules + model (if it loads)
    uv run python scripts/baseline_probe.py --rules-only
"""

from __future__ import annotations

import argparse
import json
import platform
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def _git(*args: str) -> str:
    try:
        return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()  # noqa: S603,S607
    except Exception:
        return "unknown"


def _load(name: str) -> list[dict]:
    path = ROOT / "tests" / "data" / name
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--rules-only", action="store_true")
    args = ap.parse_args()

    from app.utils.risk import compute_risk_score

    model = None
    load_seconds = None
    if not args.rules_only:
        t0 = time.perf_counter()
        from app.models.risk_model import RiskModel

        model = RiskModel(ROOT / "models" / "risk_lora")
        load_seconds = round(time.perf_counter() - t0, 2)
        if not model.is_loaded:
            print("Model did NOT load. Model rows will be marked not_run.")

    cases = [("f1", c) for c in _load("f1_cases.jsonl")] + [("sample", c) for c in _load("sample_set.jsonl")]
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    commit = _git("rev-parse", "--short", "HEAD")
    dirty = bool(_git("status", "--porcelain"))
    out_dir = ROOT / "results" / "baseline"
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / f"{stamp}-{commit}{'-dirty' if dirty else ''}.jsonl"

    header = {
        "type": "provenance",
        "utc": stamp,
        "commit": commit,
        "dirty_tree": dirty,
        "python": platform.python_version(),
        "os": platform.platform(),
        "cpu": platform.processor(),
        "command": " ".join(sys.argv),
        "model_loaded": bool(model and model.is_loaded),
        "model_load_seconds": load_seconds,
    }
    rows = [header]
    for kind, c in cases:
        text = c["text"]
        h = compute_risk_score(text) if text else (0.0, 0.0, "low", [], "")
        row = {
            "type": "case", "set": kind, "id": c["id"], "expected": c["expected"],
            "rules_score": h[0], "rules_level": h[2],
            "rules_flagged": [p["phrase"] for p in h[3]],
        }
        if model is not None and model.is_loaded and text:
            t0 = time.perf_counter()
            s = model.score(text)
            row.update({
                "final_score": s[0], "final_level": s[2],
                "model_score": s[5].get("lora_score"),
                "method": s[5].get("ensemble_method"),
                "seconds": round(time.perf_counter() - t0, 3),
            })
        else:
            row["model_score"] = "not_run"
        rows.append(row)

    with out.open("w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"wrote {out.relative_to(ROOT)} ({len(rows) - 1} cases)")


if __name__ == "__main__":
    main()
