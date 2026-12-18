"""Reads settings from backend/.env (never committed)."""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parents[1]
load_dotenv(BACKEND_DIR / ".env")


@dataclass(frozen=True)
class Settings:
    mongodb_uri: str
    mongodb_db: str


def get_settings() -> Settings:
    uri = os.getenv("MONGODB_URI")
    if not uri:
        raise RuntimeError(
            "MONGODB_URI is not set. Copy backend/.env.example to backend/.env "
            "and fill in your connection string."
        )
    return Settings(mongodb_uri=uri, mongodb_db=os.getenv("MONGODB_DB", "f1_telemetry"))