import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

# Before any app import: no model, no rate limit, private data into a temp folder.
os.environ.setdefault("URDUSTACK_MODEL", "off")
os.environ.setdefault("URDUSTACK_RATE_PER_MIN", "1000000")
os.environ.setdefault("URDUSTACK_PRIVATE_DIR", str(ROOT / ".pytest_cache" / "private"))

import pytest  # noqa: E402


def load_cases(name: str) -> list[dict]:
    path = ROOT / "tests" / "data" / name
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


class FakeModel:
    """Stands in for the trained model: ready, returns a fixed score."""

    version = "fake"

    def __init__(self, score: float = 0.5):
        from app.models.risk_model import ModelState

        self.state = ModelState.READY
        self._score = score

    @property
    def is_loaded(self) -> bool:
        return True

    def predict(self, text: str) -> float:
        return self._score


@pytest.fixture
def fake_model():
    return FakeModel(0.5)


@pytest.fixture(scope="session")
def real_model():
    from app.models.risk_model import RiskModel

    m = RiskModel()
    if not m.is_loaded:
        pytest.skip(f"real model not available: {m.error}")
    return m


@pytest.fixture
def client():
    from fastapi.testclient import TestClient

    from app.main import app
    from app.models.model_manager import reset_model_manager

    reset_model_manager()
    with TestClient(app) as c:
        yield c
