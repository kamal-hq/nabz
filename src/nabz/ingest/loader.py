"""Idempotent database and CSV loaders for PSX ingestion."""

from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path

from nabz.db.schema import get_connection
from nabz.paths import DB_PATH, SEED_DATA_DIR

FINANCIAL_COLUMNS = [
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
]


@dataclass
class LoadStats:
    """Counts recorded while loading records."""

    inserted: int = 0
    duplicates_rejected: int = 0
    negatives_rejected: int = 0


def load_prices(
    rows: list[dict[str, object]],
    db_path: Path = DB_PATH,
) -> LoadStats:
    """Validate and insert daily equity prices, rejecting negatives and duplicates."""
    stats = LoadStats()
    seen_keys: set[tuple[str, str]] = set()
    valid_rows: list[
        tuple[str, str, float | None, float | None, float | None, float, int | None]
    ] = []

    for r in rows:
        symbol = str(r["symbol"]).strip().upper()
        date_str = str(r["date"]).strip()
        close = float(r["close"])
        open_p = float(r["open"]) if r.get("open") is not None else None
        high_p = float(r["high"]) if r.get("high") is not None else None
        low_p = float(r["low"]) if r.get("low") is not None else None
        vol = int(r["volume"]) if r.get("volume") is not None else None

        if (
            close < 0
            or (open_p is not None and open_p < 0)
            or (high_p is not None and high_p < 0)
            or (low_p is not None and low_p < 0)
            or (vol is not None and vol < 0)
        ):
            stats.negatives_rejected += 1
            continue

        key = (symbol, date_str)
        if key in seen_keys:
            stats.duplicates_rejected += 1
            continue
        seen_keys.add(key)
        valid_rows.append((symbol, date_str, open_p, high_p, low_p, close, vol))

    with get_connection(db_path) as conn:
        existing = {
            (row["symbol"], row["date"])
            for row in conn.execute("SELECT symbol, date FROM fact_price_daily").fetchall()
        }
        to_insert = []
        for item in valid_rows:
            if (item[0], item[1]) in existing:
                stats.duplicates_rejected += 1
            else:
                to_insert.append(item)

        conn.executemany(
            """
            INSERT INTO fact_price_daily (symbol, date, open, high, low, close, volume)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            to_insert,
        )
        conn.commit()
        stats.inserted = len(to_insert)

    return stats


def load_index(
    rows: list[dict[str, object]],
    db_path: Path = DB_PATH,
) -> LoadStats:
    """Validate and insert daily index series, rejecting negatives and duplicates."""
    stats = LoadStats()
    seen_keys: set[tuple[str, str]] = set()
    valid_rows: list[tuple[str, str, float]] = []

    for r in rows:
        index_name = str(r["index_name"]).strip().upper()
        date_str = str(r["date"]).strip()
        close = float(r["close"])
        if close < 0:
            stats.negatives_rejected += 1
            continue
        key = (index_name, date_str)
        if key in seen_keys:
            stats.duplicates_rejected += 1
            continue
        seen_keys.add(key)
        valid_rows.append((index_name, date_str, close))

    with get_connection(db_path) as conn:
        existing = {
            (row["index_name"], row["date"])
            for row in conn.execute("SELECT index_name, date FROM fact_index_daily").fetchall()
        }
        to_insert = []
        for item in valid_rows:
            if (item[0], item[1]) in existing:
                stats.duplicates_rejected += 1
            else:
                to_insert.append(item)

        conn.executemany(
            """
            INSERT INTO fact_index_daily (index_name, date, close)
            VALUES (?, ?, ?)
            """,
            to_insert,
        )
        conn.commit()
        stats.inserted = len(to_insert)

    return stats


def _opt_float(val: object) -> float | None:
    if val is None or val == "":
        return None
    return float(val)


def read_financials_seed(csv_path: Path | None = None) -> list[dict[str, object]]:
    """Read financials_seed.csv if present."""
    path = csv_path or (SEED_DATA_DIR / "financials_seed.csv")
    if not path.exists():
        return []
    rows: list[dict[str, object]] = []
    with path.open("r", encoding="utf-8", newline="") as f:
        for raw in csv.DictReader(f):
            if not raw.get("symbol"):
                continue
            rows.append(
                {
                    "symbol": raw["symbol"].strip().upper(),
                    "fiscal_year": int(raw["fiscal_year"]),
                    "revenue": _opt_float(raw.get("revenue")),
                    "net_profit": _opt_float(raw.get("net_profit")),
                    "total_assets": _opt_float(raw.get("total_assets")),
                    "total_liabilities": _opt_float(raw.get("total_liabilities")),
                    "total_equity": _opt_float(raw.get("total_equity")),
                    "current_assets": _opt_float(raw.get("current_assets")),
                    "current_liabilities": _opt_float(raw.get("current_liabilities")),
                    "total_debt": _opt_float(raw.get("total_debt")),
                    "source": (raw.get("source") or "").strip() or None,
                    "verified": int(raw.get("verified") or 0),
                }
            )
    return rows


def write_financials_seed(
    rows: list[dict[str, object]],
    csv_path: Path | None = None,
) -> Path:
    """Merge with any existing verified=1 rows and write data/seed/financials_seed.csv."""
    path = csv_path or (SEED_DATA_DIR / "financials_seed.csv")
    existing = read_financials_seed(path)
    merged: dict[tuple[str, int], dict[str, object]] = {}

    for r in rows:
        key = (str(r["symbol"]).upper(), int(r["fiscal_year"]))
        merged[key] = dict(r)
    for r in existing:
        if int(r.get("verified") or 0) == 1:
            key = (str(r["symbol"]).upper(), int(r["fiscal_year"]))
            merged[key] = dict(r)

    ordered = sorted(merged.values(), key=lambda x: (str(x["symbol"]), -int(x["fiscal_year"])))
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FINANCIAL_COLUMNS)
        writer.writeheader()
        for r in ordered:
            out_row = {col: ("" if r.get(col) is None else r.get(col)) for col in FINANCIAL_COLUMNS}
            writer.writerow(out_row)
    return path


def load_financials(
    rows: list[dict[str, object]],
    db_path: Path = DB_PATH,
) -> int:
    """Upsert annual financial records into SQLite, preserving verified=1 rows."""
    if not rows:
        return 0
    with get_connection(db_path) as conn:
        for r in rows:
            conn.execute(
                """
                INSERT INTO fact_financials_annual (
                    symbol, fiscal_year, revenue, net_profit, total_assets,
                    total_liabilities, total_equity, current_assets,
                    current_liabilities, total_debt, source, verified
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(symbol, fiscal_year) DO UPDATE SET
                    revenue = excluded.revenue,
                    net_profit = excluded.net_profit,
                    total_assets = COALESCE(
                        fact_financials_annual.total_assets, excluded.total_assets
                    ),
                    total_liabilities = COALESCE(
                        fact_financials_annual.total_liabilities, excluded.total_liabilities
                    ),
                    total_equity = COALESCE(
                        fact_financials_annual.total_equity, excluded.total_equity
                    ),
                    current_assets = COALESCE(
                        fact_financials_annual.current_assets, excluded.current_assets
                    ),
                    current_liabilities = COALESCE(
                        fact_financials_annual.current_liabilities, excluded.current_liabilities
                    ),
                    total_debt = COALESCE(
                        fact_financials_annual.total_debt, excluded.total_debt
                    ),
                    source = excluded.source,
                    verified = excluded.verified
                WHERE fact_financials_annual.verified = 0
                """,
                (
                    str(r["symbol"]).upper(),
                    int(r["fiscal_year"]),
                    _opt_float(r.get("revenue")),
                    _opt_float(r.get("net_profit")),
                    _opt_float(r.get("total_assets")),
                    _opt_float(r.get("total_liabilities")),
                    _opt_float(r.get("total_equity")),
                    _opt_float(r.get("current_assets")),
                    _opt_float(r.get("current_liabilities")),
                    _opt_float(r.get("total_debt")),
                    r.get("source"),
                    int(r.get("verified") or 0),
                ),
            )
        conn.commit()
    return len(rows)
