"""TimeShift merkezi yapılandırması.

Tüm ayarlar .env dosyasından okunur. API anahtarı hiçbir zaman loglanmaz.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

try:
    from dotenv import load_dotenv
except ImportError:  # pragma: no cover
    load_dotenv = None

ROOT = Path(__file__).resolve().parent
if load_dotenv is not None:
    load_dotenv(ROOT / ".env", override=False)

DATA_DIR = ROOT / "data"
SOURCES_DIR = DATA_DIR / "sources"
PROCESSED_DIR = DATA_DIR / "processed"
RAW_DIR = DATA_DIR / "raw"
DEMO_DIR = DATA_DIR / "demo"
EVAL_DATA_DIR = DATA_DIR / "evaluation"
CACHE_DIR = DATA_DIR / "cache"
PROMPTS_DIR = ROOT / "prompts"
RESULTS_DIR = ROOT / "evaluation" / "results"

VALID_MODES = ("live", "demo", "test")

# Proje sınırları (şartname bölüm 15)
MAX_INTERVENTIONS_PER_BRANCH = 5
MAX_TIMELINE_SPAN_YEARS = 50
MAX_REVISION_ROUNDS = 2
MAX_CALLS_PER_STEP = 10
NUM_SUGGESTED_INTERVENTIONS = 3


def _int_env(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, default))
    except (TypeError, ValueError):
        return default


@dataclass
class Settings:
    mode: str = field(default_factory=lambda: os.getenv("TIMESHIFT_MODE", "demo").strip().lower())
    # Model adı koda gömülmez; .env içinden okunur. scripts/test_api.py erişilebilir modelleri listeler.
    gemini_model: str = field(default_factory=lambda: os.getenv("GEMINI_MODEL", "").strip())
    rpm_limit: int = field(default_factory=lambda: _int_env("GEMINI_RPM_LIMIT", 5))
    rpd_limit: int = field(default_factory=lambda: _int_env("GEMINI_RPD_LIMIT", 20))
    timeout_s: int = field(default_factory=lambda: _int_env("GEMINI_TIMEOUT_SECONDS", 60))
    max_retries: int = field(default_factory=lambda: _int_env("GEMINI_MAX_RETRIES", 2))
    db_path: Path = field(default_factory=lambda: Path(os.getenv("TIMESHIFT_DB", str(DATA_DIR / "timeshift.db"))))

    def __post_init__(self) -> None:
        if self.mode not in VALID_MODES:
            self.mode = "demo"

    @property
    def has_api_key(self) -> bool:
        return bool(get_api_key())


def get_api_key() -> str | None:
    """API anahtarını döndürür. Değer asla loglanmaz veya ekrana yazılmaz."""
    key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
    if key and key.strip() and not key.strip().startswith("your_"):
        return key.strip()
    return None


def mask_secret(value: str | None) -> str:
    if not value:
        return "(yok)"
    return value[:4] + "…" + "*" * 6
