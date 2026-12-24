"""Phase 2: errors are failures, splits do not leak."""

from scripts.evallib import correct, group_split, leaks, mcnemar, metrics, wilson


def test_error_is_never_a_pass():
    for expected in ("danger", "careful", "nothing", "cannot"):
        assert correct(expected, None) is False
    m = metrics([{"expected": "nothing", "got": None}])
    assert m["errors"] == 1 and m["correct"]["k"] == 0


def test_wilson_known_value():
    lo, hi = wilson(37, 45)
    assert 0.68 < lo < 0.70 and 0.90 < hi < 0.92


def test_mcnemar_identical_systems():
    assert mcnemar([True, False], [True, False])["p_value"] == 1.0


def _rows():
    rows = []
    for t in range(30):  # 30 templates x 4 fillings: same template must not cross splits
        for k in range(4):
            rows.append({"text": f"template {t} message number {k * 7} pay fee to account {t}", "template": f"T{t}"})
    for p in range(20):
        rows.append({"text": f"a different message written by person {p} about weather and food {p * p}", "person": f"P{p}"})
    rows.append({"text": "exactly the same text appears twice here", "source": "a"})
    rows.append({"text": "exactly the same text appears twice here!", "source": "b"})
    return rows


def test_group_split_has_no_leaks():
    rows = _rows()
    splits = group_split(rows)
    assert leaks(rows, splits) == []
    assert {"train", "dev", "test"} <= set(splits) or len(set(splits)) >= 2


def test_leak_detector_finds_a_random_split_leak():
    rows = _rows()
    bad = ["train" if i % 2 else "test" for i in range(len(rows))]
    assert leaks(rows, bad)


def test_cohen_kappa():
    from scripts.evallib import cohen_kappa

    assert cohen_kappa(["a", "b", "a", "b"], ["a", "b", "a", "b"]) == 1.0
    assert cohen_kappa(["a", "a", "b", "b"], ["a", "b", "a", "b"]) == 0.0
    import pytest

    with pytest.raises(ValueError):
        cohen_kappa([], [])


def test_lock_and_verify(tmp_path, monkeypatch):
    import scripts.lock_set as ls

    monkeypatch.setattr(ls, "LOCKED", tmp_path / "locked")
    src = tmp_path / "s.jsonl"
    src.write_text('{"id": 1}\n', encoding="utf-8")
    monkeypatch.setattr("sys.argv", ["x", str(src), "--name", "t1"])
    ls.main()
    locked = tmp_path / "locked" / "t1.jsonl"
    assert ls.verify(locked) == "t1"
    import os
    import stat

    os.chmod(locked, stat.S_IWRITE | stat.S_IREAD)
    locked.write_text('{"id": 2}\n', encoding="utf-8")
    import pytest

    with pytest.raises(SystemExit):
        ls.verify(locked)
    with pytest.raises(SystemExit):
        ls.verify(src)
