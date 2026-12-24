"""Measure model load time, memory and time per message at 10, 50 and 500 words.

Prints one JSON object. The current scorer runs the model once per word for explanations,
so 500-word runs are slow; use --reps to keep the run short.
"""

from __future__ import annotations

import json
import os
import platform
import statistics
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

WORDS = "aap ka account check karna hai kal milte hain bhai shukriya".split()


def _rss_mb() -> float:
    try:
        import psutil

        return round(psutil.Process(os.getpid()).memory_info().rss / 2**20, 1)
    except ImportError:
        return -1.0


def _text(n: int) -> str:
    return " ".join(WORDS[i % len(WORDS)] for i in range(n))


def _pct(values: list[float], p: float) -> float:
    s = sorted(values)
    k = max(0, min(len(s) - 1, round(p * (len(s) - 1))))
    return round(s[k], 3)


def main() -> None:
    reps = int(sys.argv[1]) if len(sys.argv) > 1 else 5
    new_path = "--new" in sys.argv  # new check pipeline instead of the old score()
    rss0 = _rss_mb()
    t0 = time.perf_counter()
    from app.models.risk_model import RiskModel

    model = RiskModel(ROOT / "models" / "risk_lora")
    load_s = round(time.perf_counter() - t0, 2)
    if new_path:
        from app.engine.check import run_check

        def call(t: str) -> None:
            run_check(t, model)
    else:
        call = model.score
    out: dict = {"path": "run_check" if new_path else "legacy score()",
        "python": platform.python_version(), "cpu": platform.processor(), "threads": os.cpu_count(),
        "model_loaded": model.is_loaded, "load_seconds": load_s, "rss_before_mb": rss0, "rss_after_load_mb": _rss_mb(),
        "reps": reps, "by_words": {},
    }
    for n in (10, 50, 500):
        text = _text(n)
        call(text)  # warm-up
        times = []
        for _ in range(reps):
            t = time.perf_counter()
            call(text)
            times.append(time.perf_counter() - t)
        out["by_words"][n] = {"p50_s": _pct(times, 0.5), "p95_s": _pct(times, 0.95), "mean_s": round(statistics.mean(times), 3)}
    out["rss_end_mb"] = _rss_mb()
    print(json.dumps(out))


if __name__ == "__main__":
    main()
