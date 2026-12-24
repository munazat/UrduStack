"""All settings in one place (audit C5).

Paths are absolute and built from the package folder, so results never depend on the folder
the process was started from. Each value can be overridden by an environment variable.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# Exact model revisions (audit X10). Change only with a decision note and a new baseline.
BASE_MODEL_ID = "FacebookAI/xlm-roberta-base"
BASE_MODEL_REVISION = "e73636d4f797dec63c3081bb6ed5c7b0bb3f2089"
NER_MODEL_ID = "Davlan/xlm-roberta-base-wikiann-ner"
NER_MODEL_REVISION = "642b9a14e71df124c43c67e47703a91341576dfb"


def _path(env: str, default: Path) -> Path:
    value = os.getenv(env)
    if not value:
        return default
    p = Path(value)
    return p if p.is_absolute() else ROOT / p


def _bool(env: str, default: bool) -> bool:
    value = os.getenv(env)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Settings:
    env: str = field(default_factory=lambda: os.getenv("URDUSTACK_ENV", "development").lower())
    model_path: Path = field(default_factory=lambda: _path("RISK_MODEL_PATH", ROOT / "models" / "risk_lora"))
    temperature_path: Path = field(
        default_factory=lambda: _path("RISK_TEMPERATURE_PATH", ROOT / "models" / "temperature.txt")
    )
    # "off" skips loading the model (tests, rules-only dev). Production refuses "off".
    model_mode: str = field(default_factory=lambda: os.getenv("URDUSTACK_MODEL", "on").lower())
    rules_dir: Path = field(default_factory=lambda: _path("URDUSTACK_RULES_DIR", ROOT / "data" / "rules"))
    freq_map_path: Path = field(
        default_factory=lambda: _path("URDUSTACK_FREQ_MAP", ROOT / "data" / "processed" / "roman_urdu_freq.json")
    )
    rag_seed_path: Path = field(
        default_factory=lambda: _path("URDUSTACK_RAG_SEED", ROOT / "data" / "processed" / "rag_phrase_pairs.json")
    )
    private_dir: Path = field(default_factory=lambda: _path("URDUSTACK_PRIVATE_DIR", ROOT / "data" / "private"))
    max_check_chars: int = field(default_factory=lambda: int(os.getenv("URDUSTACK_MAX_CHARS", "5000")))
    max_audio_bytes: int = field(default_factory=lambda: int(os.getenv("URDUSTACK_MAX_AUDIO_BYTES", str(10 * 2**20))))
    rate_limit_per_minute: int = field(default_factory=lambda: int(os.getenv("URDUSTACK_RATE_PER_MIN", "30")))
    enable_bot: bool = field(default_factory=lambda: _bool("URDUSTACK_ENABLE_BOT", False))
    cors_origins: tuple[str, ...] = field(
        default_factory=lambda: tuple(o for o in os.getenv("CORS_ALLOW_ORIGINS", "").split(",") if o)
    )

    @property
    def production(self) -> bool:
        return self.env == "production"

    @property
    def show_docs(self) -> bool:
        return not self.production


def get_settings() -> Settings:
    return Settings()
