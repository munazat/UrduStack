"""Evaluation helpers: honest metrics and leak-free splits (Phase 2).

Rules (MASTER_PLAN Phase 2, E3.1):
- an error, timeout or skipped case is a failure, never a pass
- report per label and per script, with 95% Wilson intervals
- split by group (template, source, person, near-duplicate cluster), never by row
"""

from __future__ import annotations

import hashlib
import math
import re
import unicodedata
from collections import defaultdict
from collections.abc import Iterable

FLAGGED = {"danger", "careful"}


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (round(max(0.0, c - h), 4), round(min(1.0, c + h), 4))


def correct(expected: str, got: str | None) -> bool:
    """`got` is None for an error. Errors are never correct."""
    if got is None:
        return False
    if expected == "danger":
        return got == "danger"
    if expected == "careful":
        return got in FLAGGED
    if expected == "nothing":
        return got == "nothing"
    if expected == "cannot":
        return got == "cannot"
    return False


def metrics(rows: list[dict]) -> dict:
    """rows: {expected, got (None = error), labels?, script?}."""
    out: dict = {"n": len(rows), "errors": sum(r["got"] is None for r in rows)}
    k = sum(correct(r["expected"], r["got"]) for r in rows)
    out["correct"] = {"k": k, "n": len(rows), "ci95": wilson(k, len(rows))}
    pos = [r for r in rows if r["expected"] in FLAGGED]
    neg = [r for r in rows if r["expected"] == "nothing"]
    tp = sum(r["got"] in FLAGGED for r in pos)
    fp = sum(r["got"] in FLAGGED for r in neg)
    out["recall_flagged"] = {"k": tp, "n": len(pos), "ci95": wilson(tp, len(pos))}
    out["false_alarm_rate"] = {"k": fp, "n": len(neg), "ci95": wilson(fp, len(neg))}
    by_label: dict[str, list[bool]] = defaultdict(list)
    for r in pos:
        for lab in r.get("labels") or []:
            by_label[lab].append(r["got"] in FLAGGED)
    out["recall_by_label"] = {lab: {"k": sum(v), "n": len(v), "ci95": wilson(sum(v), len(v))} for lab, v in sorted(by_label.items())}
    by_script: dict[str, list[bool]] = defaultdict(list)
    for r in rows:
        by_script[r.get("script", "unknown")].append(correct(r["expected"], r["got"]))
    out["correct_by_script"] = {s: {"k": sum(v), "n": len(v), "ci95": wilson(sum(v), len(v))} for s, v in sorted(by_script.items())}
    return out


def mcnemar(a: list[bool], b: list[bool]) -> dict:
    """Paired comparison of two systems on the same cases (exact binomial on discordant pairs)."""
    b01 = sum((not x) and y for x, y in zip(a, b, strict=True))
    b10 = sum(x and (not y) for x, y in zip(a, b, strict=True))
    n = b01 + b10
    if n == 0:
        return {"only_a": 0, "only_b": 0, "p_value": 1.0}
    k = min(b01, b10)
    p = sum(math.comb(n, i) for i in range(k + 1)) / 2**n
    return {"only_a": b10, "only_b": b01, "p_value": round(min(1.0, 2 * p), 4)}


# ---------------------------------------------------------------- leak-free splitting
def _norm(text: str) -> str:
    t = unicodedata.normalize("NFKC", text).lower()
    t = re.sub(r"\d+", "0", t)
    return re.sub(r"\W+", " ", t).strip()


def _shingles(text: str, n: int = 5) -> set[str]:
    t = _norm(text)
    return {t[i : i + n] for i in range(max(1, len(t) - n + 1))}


def near_duplicate_clusters(texts: list[str], threshold: float = 0.8) -> list[int]:
    """Union-find over Jaccard similarity of character 5-grams. O(n^2): fine for ≤20k rows."""
    parent = list(range(len(texts)))

    def find(i: int) -> int:
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    sh = [_shingles(t) for t in texts]
    for i in range(len(texts)):
        for j in range(i + 1, len(texts)):
            inter = len(sh[i] & sh[j])
            if inter and inter / len(sh[i] | sh[j]) >= threshold:
                parent[find(i)] = find(j)
    return [find(i) for i in range(len(texts))]


def _group_ids(rows: list[dict], keys: Iterable[str]) -> list[int]:
    """Rows sharing any key value, or in one near-duplicate cluster, get the same group id."""
    n = len(rows)
    parent = list(range(n))

    def find(i: int) -> int:
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    def union(i: int, j: int) -> None:
        parent[find(i)] = find(j)

    for key in list(keys):
        first: dict[str, int] = {}
        for i, r in enumerate(rows):
            v = r.get(key)
            if v in (None, ""):
                continue
            if v in first:
                union(i, first[v])
            else:
                first[v] = i
    for i, c in enumerate(near_duplicate_clusters([r["text"] for r in rows])):
        union(i, c)
    return [find(i) for i in range(n)]


def _unit_hash(salt: str, g: int) -> float:
    return int(hashlib.sha256(f"{salt}:{g}".encode()).hexdigest()[:8], 16) / 0xFFFFFFFF


def group_split(rows: list[dict], keys: Iterable[str] = ("template", "source", "person"),
                ratios: tuple[float, float, float] = (0.8, 0.1, 0.1), salt: str = "urdustack-v1") -> list[str]:
    """Assign 'train' / 'dev' / 'test' so that rows sharing any key value or a near-duplicate cluster
    land in the same split."""
    out = []
    for g in _group_ids(rows, keys):
        h = _unit_hash(salt, g)
        out.append("train" if h < ratios[0] else "dev" if h < ratios[0] + ratios[1] else "test")
    return out


def stratified_group_split(rows: list[dict], keys: Iterable[str] = ("template", "person"), dev_share: float = 0.15,
                           min_groups: int = 3, salt: str = "urdustack-v1") -> list[str]:
    """'train' / 'dev' by whole groups, so that every label with at least `min_groups` groups gets dev examples.

    Rarest labels are served first. A label's groups move to dev (smallest first, then a fixed hash order) until about `dev_share`
    of its rows are in dev, always leaving at least two of its groups in train. Harmless groups (no labels) are
    then filled up to the same share. Rows of one group never sit in two splits."""
    gid = _group_ids(rows, keys)
    members: dict[int, list[int]] = defaultdict(list)
    for i, g in enumerate(gid):
        members[g].append(i)
    order = sorted(members, key=lambda g: _unit_hash(salt, g))
    labels_of = {g: {lab for i in members[g] for lab in rows[i].get("labels", [])} for g in order}
    in_dev: set[int] = set()

    def rows_with(lab: str | None, groups) -> int:
        if lab is None:
            return sum(1 for g in groups for i in members[g] if not rows[i].get("labels"))
        return sum(1 for g in groups for i in members[g] if lab in rows[i].get("labels", []))

    all_labels = sorted({lab for ls in labels_of.values() for lab in ls})
    by_rarity = sorted(all_labels, key=lambda lab: sum(lab in labels_of[g] for g in order))
    for lab in by_rarity + [None]:
        mine = [g for g in order if (lab in labels_of[g] if lab else not labels_of[g])]
        if lab is not None and len(mine) < min_groups:
            continue
        target = dev_share * rows_with(lab, mine)
        have = rows_with(lab, [g for g in mine if g in in_dev])
        left_in_train = sorted((g for g in mine if g not in in_dev), key=lambda g: len(members[g]))
        for g in list(left_in_train):  # small groups first, so a label does not overshoot its share
            if have >= target or len(left_in_train) <= 2:
                break
            n_lab = rows_with(lab, [g])
            if have and have + n_lab > 2 * target:
                continue
            in_dev.add(g)
            left_in_train.remove(g)
            have += n_lab
    return ["dev" if g in in_dev else "train" for g in gid]


def leaks(rows: list[dict], splits: list[str], keys: Iterable[str] = ("template", "source", "person")) -> list[str]:
    """Every key value and near-duplicate cluster must sit in exactly one split."""
    problems = []
    for key in list(keys):
        seen: dict[str, set[str]] = defaultdict(set)
        for r, s in zip(rows, splits, strict=True):
            if r.get(key) not in (None, ""):
                seen[r[key]].add(s)
        problems += [f"{key}={v} in {sorted(ss)}" for v, ss in seen.items() if len(ss) > 1]
    clusters: dict[int, set[str]] = defaultdict(set)
    for c, s in zip(near_duplicate_clusters([r["text"] for r in rows]), splits, strict=True):
        clusters[c].add(s)
    problems += [f"near-duplicate cluster {c} in {sorted(ss)}" for c, ss in clusters.items() if len(ss) > 1]
    return problems


def sha256_file(path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def cohen_kappa(a: list[str], b: list[str]) -> float:
    """Agreement between two labellers beyond chance. Phase 2 needs >= 0.75 on a 20% double-labelled sample."""
    if len(a) != len(b) or not a:
        raise ValueError("need two equal, non-empty label lists")
    n = len(a)
    po = sum(x == y for x, y in zip(a, b, strict=True)) / n
    cats = set(a) | set(b)
    pe = sum((a.count(c) / n) * (b.count(c) / n) for c in cats)
    return 1.0 if pe == 1 else round((po - pe) / (1 - pe), 4)
