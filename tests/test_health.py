"""Audit C4: a missing model must be visible, and production must refuse to start without it."""

import pytest

from app.models.model_manager import ModelManager, ModelStartupError
from app.models.risk_model import ModelState, RiskModel


def test_missing_model_is_failed_with_reason(tmp_path, monkeypatch):
    monkeypatch.setenv("RISK_MODEL_PATH", str(tmp_path / "nope"))
    m = RiskModel()
    assert m.state == ModelState.FAILED and "adapter not found" in m.error
    with pytest.raises(RuntimeError):
        m.predict("x")


def test_production_refuses_to_start_without_model(tmp_path, monkeypatch):
    monkeypatch.setenv("URDUSTACK_ENV", "production")
    monkeypatch.setenv("URDUSTACK_MODEL", "on")
    monkeypatch.setenv("RISK_MODEL_PATH", str(tmp_path / "nope"))
    with pytest.raises(ModelStartupError):
        ModelManager().start()


def test_production_refuses_model_off(monkeypatch):
    monkeypatch.setenv("URDUSTACK_ENV", "production")
    monkeypatch.setenv("URDUSTACK_MODEL", "off")
    with pytest.raises(ModelStartupError):
        ModelManager().start()


def test_development_starts_degraded(tmp_path, monkeypatch):
    monkeypatch.setenv("URDUSTACK_MODEL", "on")
    monkeypatch.setenv("RISK_MODEL_PATH", str(tmp_path / "nope"))
    mm = ModelManager()
    mm.start()
    mm._thread.join(timeout=30)
    assert mm.risk_state() == "failed" and not mm.ready()


def test_docs_hidden_in_production():
    import subprocess
    import sys

    code = ("import os;os.environ.update(URDUSTACK_ENV='production');"
            "from app.main import app;print(app.docs_url, app.openapi_url)")
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, cwd=str(__import__('tests.conftest', fromlist=['ROOT']).ROOT))
    assert out.stdout.strip() == "None None", out.stderr
