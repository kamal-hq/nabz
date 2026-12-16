"""Idempotent SQLite schema management and seed loading."""

from __future__ import annotations

import csv
import sqlite3
from datetime import UTC, datetime
from pathlib import Path

from nabz.paths import DB_PATH, MIGRATIONS_DIR, SEED_DATA_DIR


def get_connection(db_path: Path = DB_PATH) -> sqlite3.Connection:
    """Open a SQLite connection with foreign keys enabled."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def apply_migrations(
    db_path: Path = DB_PATH, migrations_dir: Path = MIGRATIONS_DIR
) -> list[str]:
    """Apply pending SQL migrations in sorted order and return applied versions."""
    applied_now: list[str] = []
    migration_files = sorted(migrations_dir.glob("*.sql"))
    with get_connection(db_path) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS schema_migrations (
                version TEXT PRIMARY KEY,
                applied_at TEXT NOT NULL
            );
            """
        )
        rows = conn.execute("SELECT version FROM schema_migrations").fetchall()
        already_applied = {row["version"] for row in rows}
        for sql_file in migration_files:
            version = sql_file.stem
            if version in already_applied:
                continue
            sql_text = sql_file.read_text(encoding="utf-8")
            conn.executescript(sql_text)
            conn.execute(
                "INSERT INTO schema_migrations (version, applied_at) VALUES (?, ?)",
                (version, datetime.now(UTC).isoformat()),
            )
            applied_now.append(version)
        conn.commit()
    return applied_now


def seed_universe(
    db_path: Path = DB_PATH, universe_csv: Path | None = None
) -> int:
    """Upsert KSE-30 universe companies from CSV into dim_company."""
    csv_path = universe_csv or (SEED_DATA_DIR / "universe.csv")
    if not csv_path.exists():
        return 0
    count = 0
    with csv_path.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        rows = [
            (
                row["symbol"].strip().upper(),
                row["name"].strip(),
                row["sector"].strip(),
            )
            for row in reader
            if row.get("symbol", "").strip()
        ]
    with get_connection(db_path) as conn:
        conn.executemany(
            """
            INSERT INTO dim_company (symbol, name, sector)
            VALUES (?, ?, ?)
            ON CONFLICT(symbol) DO UPDATE SET
                name = excluded.name,
                sector = excluded.sector
            """,
            rows,
        )
        conn.commit()
        count = len(rows)
    return count


def init_db(
    db_path: Path = DB_PATH,
    migrations_dir: Path = MIGRATIONS_DIR,
    universe_csv: Path | None = None,
    financials_csv: Path | None = None,
) -> dict[str, int | list[str]]:
    """Idempotently initialize SQLite, seed dim_company, and load financials seed if present."""
    applied = apply_migrations(db_path=db_path, migrations_dir=migrations_dir)
    seeded = seed_universe(db_path=db_path, universe_csv=universe_csv)
    fin_path = financials_csv or (SEED_DATA_DIR / "financials_seed.csv")
    if universe_csv is None and fin_path.exists():
        from nabz.ingest.loader import load_financials, read_financials_seed

        load_financials(read_financials_seed(fin_path), db_path=db_path)
    return {"applied_migrations": applied, "seeded_companies": seeded}
