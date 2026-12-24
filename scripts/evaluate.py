"""One evaluation runner (Phase 2 step 7).

    uv run python scripts/evaluate.py --model current --set tests/data/sample_set.jsonl
    uv run python scripts/evaluate.py --model none --set tests/data/variants.jsonl   # signals only

--model: current (trained model) | none (no model; "nothing" becomes "cannot") | fake:<score>
Writes results/runs/<utc>-<commit>-<set>-<model>/ with provenance.json, outputs.jsonl, failures.jsonl, metrics.json.
An error is a failure, never a pass. The locked test set may only be read through this runner (--locked logs access).
"""

from __future__ import annotations

import argparse
import json
import platform
import subprocess
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from scripts.evallib import correct, metrics, sha256_file  # noqa: E402


def _git(*a: str) -> str:
    try:
        return subprocess.check_output(["git", *a], cwd=ROOT, text=True).strip()  # noqa: S603,S607
    except Exception:
        return "unknown"


def _model(spec: str):
    if spec == "none":
        return None
    if spec.startswith("fake:"):
        from tests.conftest import FakeModel

        return FakeModel(float(spec.split(":", 1)[1]))
    from app.models.risk_model import RiskModel

    m = RiskModel()
    if not m.is_loaded:
        raise SystemExit(f"model not loaded: {m.error}")
    return m


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="current")
    ap.add_argument("--set", required=True, type=Path)
    ap.add_argument("--system", default="policy", choices=["policy", "model_only", "old_max", "old_rules"],
                    help="policy = product path; others are baselines (score >=0.7 danger, >=0.4 careful)")
    ap.add_argument("--locked", action="store_true", help="the set is the locked test set; access is logged")
    a = ap.parse_args()

    from app.engine.check import POLICY_VERSION, run_check
    from app.engine.signals import load_rules

    rows = [json.loads(x) for x in a.set.read_text(encoding="utf-8").splitlines() if x.strip()]
    rows = [r for r in rows if r.get("expected") in ("danger", "careful", "nothing", "cannot")]
    model = _model(a.model)
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    commit = _git("rev-parse", "--short", "HEAD")
    out_dir = ROOT / "results" / "runs" / f"{stamp}-{commit}-{a.set.stem}-{a.model.replace(':', '')}-{a.system}"
    out_dir.mkdir(parents=True, exist_ok=False)
    if a.locked:
        from scripts.lock_set import verify

        verify(a.set)
        with (ROOT / "results" / "locked_access.log").open("a", encoding="utf-8") as f:
            f.write(f"{stamp}\t{commit}\t{a.model}\t{a.set}\n")

    outputs, t_all = [], time.perf_counter()
    from app.utils.risk import compute_risk_score

    def level(x: float) -> str:
        return "danger" if x >= 0.7 else "careful" if x >= 0.4 else "nothing"

    def baseline(text: str) -> tuple[str, str]:
        rules = compute_risk_score(text)[0] if text else 0.0
        if a.system == "old_rules":
            return level(rules), "old_rules"
        m = model._raw_risk(text) if text else 0.0  # first 128 tokens, like the old code
        return level(m if a.system == "model_only" else max(m, rules)), a.system

    for r in rows:
        t0 = time.perf_counter()
        try:
            if a.system == "policy":
                res = run_check(r["text"], model)
                got, decided, err = res.result, res.decided_by, None
            else:
                (got, decided), err = baseline(r["text"]), None
            if decided.startswith("error"):
                got, err = None, decided
        except Exception as exc:  # counted as failure
            got, decided, err = None, "exception", f"{type(exc).__name__}: {exc}"
        outputs.append({"id": r["id"], "expected": r["expected"], "got": got, "decided_by": decided, "error": err,
                        "labels": r.get("labels", []), "script": r.get("script", "unknown"),
                        "origin": r.get("origin", "written_by_person"), "seconds": round(time.perf_counter() - t0, 4)})

    m = metrics(outputs)
    m["by_origin"] = {o: metrics([x for x in outputs if x["origin"] == o])["correct"] for o in sorted({x["origin"] for x in outputs})}
    prov = {"utc": stamp, "commit": commit, "dirty_tree": bool(_git("status", "--porcelain")), "command": " ".join(sys.argv),
            "set": str(a.set.relative_to(ROOT) if a.set.is_absolute() else a.set), "set_sha256": sha256_file(a.set),
            "model": a.model, "system": a.system, "model_version": getattr(model, "version", None), "rules_version": load_rules().version,
            "policy_version": POLICY_VERSION, "python": platform.python_version(), "os": platform.platform(),
            "cpu": platform.processor(), "total_seconds": round(time.perf_counter() - t_all, 2)}
    (out_dir / "provenance.json").write_text(json.dumps(prov, indent=1), encoding="utf-8")
    (out_dir / "metrics.json").write_text(json.dumps(m, indent=1), encoding="utf-8")
    with (out_dir / "outputs.jsonl").open("w", encoding="utf-8") as f:
        for o in outputs:
            f.write(json.dumps(o, ensure_ascii=False) + "\n")
    with (out_dir / "failures.jsonl").open("w", encoding="utf-8") as f:
        for o in outputs:
            if not correct(o["expected"], o["got"]):
                f.write(json.dumps(o, ensure_ascii=False) + "\n")
    print(json.dumps({"dir": str(out_dir.relative_to(ROOT)), "n": m["n"], "errors": m["errors"], "correct": m["correct"],
                      "recall_flagged": m["recall_flagged"], "false_alarm_rate": m["false_alarm_rate"]}))


if __name__ == "__main__":
    main()
