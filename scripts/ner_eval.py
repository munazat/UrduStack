"""NER per-type precision, recall and F1, split by script (Phase 3.10).

    uv run python scripts/ner_eval.py [tests/data/ner_dev.jsonl]

Gold entities are given as (surface text, type); a prediction counts when its span equals the gold span
in the user's original text and the type matches. tests/data/ner_dev.jsonl is synthetic and small (40);
the plan needs 300 hand-labelled sentences (★M3/M4) before any claim.
"""

from __future__ import annotations

import json
import re
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def _script(text: str) -> str:
    return "urdu" if re.search(r"[\u0600-\u06ff]", text) else "latin"


def prf(tp: int, fp: int, fn: int) -> dict:
    p = tp / (tp + fp) if tp + fp else 0.0
    r = tp / (tp + fn) if tp + fn else 0.0
    f = 2 * p * r / (p + r) if p + r else 0.0
    return {"tp": tp, "fp": fp, "fn": fn, "precision": round(p, 3), "recall": round(r, 3), "f1": round(f, 3)}


def main(path: Path) -> dict:
    from app.models.ner_model import NERModel

    m = NERModel()
    if not m.is_loaded:
        raise SystemExit("NER model could not load: this is a failure, not a pass")
    counts: dict[tuple[str, str], list[int]] = defaultdict(lambda: [0, 0, 0])
    for line in path.read_text(encoding="utf-8").splitlines():
        r = json.loads(line)
        gold = set()
        for surface, typ in r["ents"]:
            i = r["text"].index(surface)
            gold.add((i, i + len(surface), typ))
        pred = {(e["start"], e["end"], e["entity_group"]) for e in m.extract_entities(r["text"])}
        sc = _script(r["text"])
        types = {t for *_, t in gold | pred}
        for typ in types:
            g = {x for x in gold if x[2] == typ}
            p = {x for x in pred if x[2] == typ}
            for k in ((sc, typ), ("all", typ)):
                counts[k][0] += len(g & p)
                counts[k][1] += len(p - g)
                counts[k][2] += len(g - p)
    out = {f"{s}/{t}": prf(*v) for (s, t), v in sorted(counts.items())}
    return out


if __name__ == "__main__":
    p = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "tests/data/ner_dev.jsonl"
    print(json.dumps(main(p), indent=1))
