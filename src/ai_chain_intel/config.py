from __future__ import annotations

import os
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]
CONFIG_DIR = PROJECT_ROOT / "config"
DATA_DIR = PROJECT_ROOT / "data"
SEED_DIR = DATA_DIR / "seed"
REPORTS_DIR = PROJECT_ROOT / "reports"
DEFAULT_DB_PATH = DATA_DIR / "ai_chain_intel.db"


def get_db_path() -> Path:
    value = os.getenv("AI_CHAIN_DB_PATH")
    if not value:
        return DEFAULT_DB_PATH
    path = Path(value)
    return path if path.is_absolute() else PROJECT_ROOT / path


def ensure_runtime_dirs() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

