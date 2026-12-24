"""Small secret and private-path scanner.

Used before every queued step and in pre-commit. It is a pattern scan, not a full
secret scanner: CI also runs gitleaks.

Usage:
    python scripts/secret_scan.py                 # files git would add (tracked + untracked, not ignored)
    python scripts/secret_scan.py --history       # every blob in every commit
    python scripts/secret_scan.py FILE [FILE...]  # given files (pre-commit)
Exit code 1 when something is found.
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

PATTERNS = {
    "aws_key": r"AKIA[0-9A-Z]{16}",
    "github_token": r"gh[pousr]_[A-Za-z0-9]{36}|github_pat_[A-Za-z0-9_]{40,}",
    "huggingface_token": r"hf_[A-Za-z0-9]{30,}",
    "openai_like_key": r"sk-[A-Za-z0-9_-]{20,}",
    "slack_token": r"xox[baprs]-[A-Za-z0-9-]{10,}",
    "google_api_key": r"AIza[0-9A-Za-z_-]{35}",
    "private_key": r"-----BEGIN [A-Z ]*PRIVATE KEY",
    "twilio_sid_or_key": r"\b(?:AC|SK)[a-f0-9]{32}\b",
    "assigned_secret": r"(?i:api[_-]?key|secret|token|password|passwd)[\"' ]*[:=] *[\"'][^\"' ]{8,}[\"']",
    "windows_user_path": r"[A-Za-z]:\\Users\\[A-Za-z0-9._-]+\\",
}
_RE = re.compile("|".join(f"(?P<{k}>{v})" for k, v in PATTERNS.items()))
SKIP_SUFFIXES = {".png", ".jpg", ".pdf", ".pptx", ".safetensors", ".ttf", ".bin", ".lock"}
SKIP_NAMES = {"tokenizer.json", "secret_scan.py"}


def _scan_text(name: str, text: str) -> list[str]:
    hits = []
    for i, line in enumerate(text.splitlines(), 1):
        for m in _RE.finditer(line):
            hits.append(f"{name}:{i}: {m.lastgroup}")
    return hits


def _skip(name: str) -> bool:
    p = Path(name)
    return p.suffix.lower() in SKIP_SUFFIXES or p.name in SKIP_NAMES


def _git(*args: str) -> str:
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True, encoding="utf-8", errors="replace")  # noqa: S603,S607


def main(argv: list[str]) -> int:
    hits: list[str] = []
    if argv[:1] == ["--history"]:
        for rev in _git("rev-list", "--all").split():
            for name in _git("ls-tree", "-r", "--name-only", rev).splitlines():
                if not _skip(name):
                    hits += _scan_text(f"{rev[:7]}:{name}", _git("show", f"{rev}:{name}"))
        hits = sorted(set(h.split(":", 1)[1] for h in hits))
    else:
        files = argv or _git("ls-files", "--cached", "--others", "--exclude-standard").splitlines()
        for name in files:
            path = ROOT / name
            if _skip(name) or not path.is_file():
                continue
            hits += _scan_text(name, path.read_text(encoding="utf-8", errors="replace"))
    for h in hits:
        print(h)
    print(f"secret_scan: {len(hits)} finding(s)")
    return 1 if hits else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
