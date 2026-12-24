"""Transliteration and keep-as-is checks (Phase 3 done-when).

    uv run python scripts/translit_eval.py

1. Character error rate (CER) on tests/data/translit_pairs.jsonl (50 held-out sentences, synthetic, native
   review pending ★M4) for: old pipeline, new dictionary + phonetic, new phonetic alone, old phonetic alone.
2. English kept: on English rows of the dev sets, the share of word tokens returned unchanged (target >= 98%).
3. URLs, numbers, money, phone, emoji kept: share unchanged (target 100%).
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def edit_distance(a: str, b: str) -> int:
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def cer(pairs: list[tuple[str, str]]) -> float:
    errs = sum(edit_distance(h, r) for h, r in pairs)
    return round(errs / max(1, sum(len(r) for _, r in pairs)), 4)


def main() -> dict:
    from app.engine.language import normalize, phonetic, tokenize
    from app.utils.normalization import normalize_text as old_normalize
    from app.utils.transliterate import transliterate as old_phonetic

    rows = [json.loads(x) for x in (ROOT / "tests/data/translit_pairs.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]

    def words_only(f):
        return lambda s: " ".join(f(w) for w in s.split())

    systems = {"old_pipeline": old_normalize, "new_dictionary_phonetic": lambda s: normalize(s).output,
               "new_phonetic_only": words_only(phonetic), "old_phonetic_only": words_only(old_phonetic)}
    out: dict = {"n_sentences": len(rows), "cer": {}}
    for name, f in systems.items():
        out["cer"][name] = cer([(f(r["roman"]), r["urdu"]) for r in rows])

    sources: dict[str, int] = {}
    for r in rows:
        for p in normalize(r["roman"]).pieces:
            if p.kind == "word":
                sources[p.source] = sources.get(p.source, 0) + 1
    out["new_sources"] = sources

    kept_en = total_en = kept_sp = total_sp = 0
    for name in ("guide_examples", "fresh_v2", "harmless_twins"):
        for line in (ROOT / f"tests/data/{name}.jsonl").read_text(encoding="utf-8").splitlines():
            r = json.loads(line)
            res = normalize(r["text"])
            for p in res.pieces:
                if p.kind in ("url", "number", "money", "phone", "emoji", "email"):
                    total_sp += 1
                    kept_sp += p.out == p.text
                elif p.kind == "word" and r.get("script") == "english":
                    total_en += 1
                    kept_en += p.out == p.text
            assert "".join(t.text for t in tokenize(r["text"])) == r["text"]
    out["english_kept"] = {"k": kept_en, "n": total_en, "rate": round(kept_en / max(1, total_en), 4)}
    out["special_kept"] = {"k": kept_sp, "n": total_sp, "rate": round(kept_sp / max(1, total_sp), 4)}
    return out


if __name__ == "__main__":
    print(json.dumps(main(), indent=1))
