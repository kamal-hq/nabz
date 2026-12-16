"""Shared test fixtures for Nabz."""

from __future__ import annotations

import csv
from pathlib import Path

import pytest

from nabz.db.schema import init_db


@pytest.fixture()
def tmp_db(tmp_path: Path) -> Path:
    """Return a temporary SQLite DB path initialized with migrations and a mini universe."""
    universe_csv = tmp_path / "universe.csv"
    with universe_csv.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["symbol", "name", "sector"])
        writer.writerow(["LUCK", "Lucky Cement Limited", "CEMENT"])
        writer.writerow(["HBL", "Habib Bank Limited", "COMMERCIAL BANKS"])
        writer.writerow(["FFC", "Fauji Fertilizer Company Limited", "FERTILIZER"])
    db_path = tmp_path / "test_nabz.db"
    init_db(db_path=db_path, universe_csv=universe_csv)
    return db_path
