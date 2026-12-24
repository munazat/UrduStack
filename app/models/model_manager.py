"""Holds the loaded models and their state.

Development: the risk model loads in a background thread; /health/live answers at once and
/health/ready says "loading" until it is ready. Production: start-up waits for the model and
stops with a clear error if it cannot load (audit C4).
"""

from __future__ import annotations

import threading

from app.config import get_settings
from app.models.risk_model import ModelState, RiskModel


class ModelStartupError(RuntimeError):
    pass


class ModelManager:
    def __init__(self) -> None:
        self.settings = get_settings()
        self.risk: RiskModel | None = None
        self._thread: threading.Thread | None = None

    def start(self) -> None:
        if self.settings.model_mode == "off":
            if self.settings.production:
                raise ModelStartupError("URDUSTACK_MODEL=off is not allowed in production")
            self.risk = None
            return
        self.risk = RiskModel(lazy=True)
        if self.settings.production:
            if self.risk.load() != ModelState.READY:
                raise ModelStartupError(f"risk model failed to load: {self.risk.error}")
            return
        self._thread = threading.Thread(target=self.risk.load, name="risk-model-load", daemon=True)
        self._thread.start()

    def risk_state(self) -> str:
        return self.risk.state.value if self.risk else ModelState.DISABLED.value

    def ready(self) -> bool:
        return self.risk is not None and self.risk.state == ModelState.READY


_manager: ModelManager | None = None


def get_model_manager() -> ModelManager:
    global _manager
    if _manager is None:
        _manager = ModelManager()
    return _manager


def reset_model_manager() -> None:
    """Tests only."""
    global _manager
    _manager = None
