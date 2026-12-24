"""Async MongoDB client for the API (ingestion keeps using db.py)."""
from __future__ import annotations

from pymongo import AsyncMongoClient

from .config import get_settings


def create_async_client() -> AsyncMongoClient:
    return AsyncMongoClient(
        get_settings().mongodb_uri,
        serverSelectionTimeoutMS=5000,
        appname="f1-telemetry-api",
    )