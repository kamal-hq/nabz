"""Phase 1 tests: SQLite schema, idempotent init, constraints, and KSE-30 universe."""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest

from nabz.db.schema import get_connection, init_db
from nabz.paths import SEED_DATA_DIR


def test_init_is_idempotent(tmp_path: Path) -> None:
    db_path = tmp_path / "nabz.db"
    universe_csv = SEED_DATA_DIR / "universe.csv"
    first = init_db(db_path=db_path, universe_csv=universe_csv)
    assert "001_init" in first["applied_migrations"]
    second = init_db(db_path=db_path, universe_csv=universe_csv)
    assert second["applied_migrations"] == []
    assert second["seeded_companies"] == first["seeded_companies"]


def test_required_tables_and_columns_exist(tmp_db: Path) -> None:
    expected = {
        "dim_company": {"symbol", "name", "sector"},
        "fact_price_daily": {"symbol", "date", "open", "high", "low", "close", "volume"},
        "fact_index_daily": {"index_name", "date", "close"},
        "fact_financials_annual": {
            "symbol",
            "fiscal_year",
            "revenue",
            "net_profit",
            "total_assets",
            "total_liabilities",
            "total_equity",
            "current_assets",
            "current_liabilities",
            "total_debt",
            "source",
            "verified",
        },
        "fact_snapshot": {
            "symbol",
            "as_of",
            "leverage_score",
            "liquidity_score",
            "profitability_score",
            "trend_score",
            "total_score",
            "band",
            "methodology_version",
        },
    }
    with get_connection(tmp_db) as conn:
        for table, cols in expected.items():
            rows = conn.execute(f"PRAGMA table_info({table})").fetchall()
            actual_cols = {r["name"] for r in rows}
            assert cols.issubset(actual_cols), f"Missing columns in {table}: {cols - actual_cols}"


def test_negative_price_and_duplicate_key_rejected(tmp_db: Path) -> None:
    with get_connection(tmp_db) as conn:
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(
                "INSERT INTO fact_price_daily (symbol, date, close, volume) VALUES (?, ?, ?, ?)",
                ("LUCK", "2026-12-01", -10.0, 100),
            )
        conn.execute(
            "INSERT INTO fact_price_daily (symbol, date, close, volume) VALUES (?, ?, ?, ?)",
            ("LUCK", "2026-12-01", 419.5, 100),
        )
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(
                "INSERT INTO fact_price_daily (symbol, date, close, volume) VALUES (?, ?, ?, ?)",
                ("LUCK", "2026-12-01", 420.0, 200),
            )


def test_foreign_key_enforced(tmp_db: Path) -> None:
    with get_connection(tmp_db) as conn:
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(
                "INSERT INTO fact_price_daily (symbol, date, close, volume) VALUES (?, ?, ?, ?)",
                ("UNKNOWN_TICKER", "2026-12-01", 10.0, 100),
            )


def test_universe_seed_has_30_kse30_companies() -> None:
    universe_csv = SEED_DATA_DIR / "universe.csv"
    assert universe_csv.exists(), "data/seed/universe.csv must exist"
    lines = [
        line.strip()
        for line in universe_csv.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    assert len(lines) == 31, f"Expected header + 30 companies, got {len(lines)}"
