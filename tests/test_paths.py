"""Audit C5: the same input gives the same output from any working folder."""

import subprocess
import sys

from tests.conftest import ROOT

CODE = (
    "import sys;sys.path.insert(0,{root!r});"
    "from app.utils.normalization import normalize_text;"
    "from app.engine.check import run_check;"
    "print(normalize_text('aap ka bank account band ho raha hai'));"
    "print(run_check('apna OTP bhej dein', None).result)"
)


def _run(cwd):
    out = subprocess.run([sys.executable, "-c", CODE.format(root=str(ROOT))], capture_output=True, cwd=cwd,
                         env={**__import__("os").environ, "PYTHONIOENCODING": "utf-8"})
    assert out.returncode == 0, out.stderr.decode("utf-8", "replace")
    return out.stdout.decode("utf-8")


def test_same_output_from_any_folder(tmp_path):
    assert _run(str(ROOT)) == _run(str(tmp_path))
