"""A4: four results only. Banned phrases must not appear in product code, UI or texts."""

import re

from tests.conftest import ROOT

BANNED = [r"looks safe", r"looks legitimate", r"scam detected", r"(?<![\w:])100%",
          r"(?<!does not prove the message )\bis safe\b"]
PLACES = ["app/engine", "app/api", "app/main.py", "static", "data/rules/explanations.json"]


def test_no_banned_wording():
    found = []
    for place in PLACES:
        base = ROOT / place
        for p in ([base] if base.is_file() else base.rglob("*")):
            if p.is_file() and p.suffix in {".py", ".html", ".js", ".json", ".txt"}:
                text = p.read_text(encoding="utf-8", errors="ignore").lower()
                for pat in BANNED:
                    if re.search(pat, text):
                        found.append((str(p.relative_to(ROOT)), pat))
    assert found == []
