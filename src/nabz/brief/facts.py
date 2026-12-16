"""Build structured daily market facts.json strictly from SQLite."""

from __future__ import annotations

import csv
import hashlib
from pathlib import Path
from typing import Any

from nabz.db.schema import get_connection
from nabz.paths import DB_PATH, SEED_DATA_DIR


def load_glossary(glossary_csv: Path | None = None) -> list[dict[str, str]]:
    """Load glossary entries from data/seed/glossary.csv."""
    path = glossary_csv or (SEED_DATA_DIR / "glossary.csv")
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8", newline="") as f:
        return [dict(r) for r in csv.DictReader(f) if r.get("term")]


def pick_term_of_day(target_date: str, glossary_csv: Path | None = None) -> dict[str, str]:
    """Deterministically pick a glossary term for a trading date."""
    entries = load_glossary(glossary_csv)
    if not entries:
        return {
            "term": "Free Float",
            "definition": "Shares available for public trading on the exchange.",
            "status": "needs_human_review",
        }
    digest = int(hashlib.sha256(target_date.encode("utf-8")).hexdigest(), 16)
    return entries[digest % len(entries)]


def get_available_trading_dates(limit: int = 10, db_path: Path = DB_PATH) -> list[str]:
    """Return the latest N trading dates present in both index and equity tables (oldest first)."""
    with get_connection(db_path) as conn:
        rows = conn.execute(
            """
            SELECT DISTINCT i.date
            FROM fact_index_daily i
            WHERE i.index_name = 'KSE100'
              AND EXISTS (SELECT 1 FROM fact_price_daily p WHERE p.date = i.date)
            ORDER BY i.date DESC
            LIMIT ?
            """,
            (limit + 1,),
        ).fetchall()
    dates = sorted(str(r["date"]) for r in rows)
    # Exclude earliest date if we only fetched limit+1 to compute prev_close; return up to `limit`
    if len(dates) > limit:
        return dates[-limit:]
    return dates[1:] if len(dates) > 1 else dates


def build_daily_facts(
    target_date: str | None = None,
    db_path: Path = DB_PATH,
    glossary_csv: Path | None = None,
) -> dict[str, Any]:
    """Assemble facts.json payload for target_date strictly from SQLite rows."""
    with get_connection(db_path) as conn:
        if target_date is None:
            row = conn.execute(
                "SELECT MAX(date) AS d FROM fact_index_daily WHERE index_name = 'KSE100'"
            ).fetchone()
            if not row or not row["d"]:
                raise ValueError("No KSE100 index rows found in database.")
            target_date = str(row["d"])

        idx_curr = conn.execute(
            "SELECT date, close FROM fact_index_daily WHERE index_name = 'KSE100' AND date = ?",
            (target_date,),
        ).fetchone()
        if idx_curr is None:
            raise ValueError(f"No KSE100 index row for date {target_date}.")

        idx_prev = conn.execute(
            """
            SELECT date, close FROM fact_index_daily
            WHERE index_name = 'KSE100' AND date < ?
            ORDER BY date DESC LIMIT 1
            """,
            (target_date,),
        ).fetchone()
        if idx_prev is None:
            raise ValueError(f"No prior KSE100 session before {target_date} to compute move.")

        prev_date = str(idx_prev["date"])
        kse_close = round(float(idx_curr["close"]), 2)
        kse_prev = round(float(idx_prev["close"]), 2)
        kse_pct = round(((kse_close - kse_prev) / kse_prev) * 100.0, 2) if kse_prev else 0.0

        companies = {
            str(r["symbol"]): {"name": str(r["name"]), "sector": str(r["sector"])}
            for r in conn.execute("SELECT symbol, name, sector FROM dim_company").fetchall()
        }

        movers: list[dict[str, Any]] = []
        sector_moves: dict[str, list[float]] = {}
        unusual_candidates: list[dict[str, Any]] = []

        for sym, meta in sorted(companies.items()):
            hist = conn.execute(
                """
                SELECT date, close, volume
                FROM fact_price_daily
                WHERE symbol = ? AND date <= ?
                ORDER BY date DESC
                LIMIT 21
                """,
                (sym, target_date),
            ).fetchall()
            if len(hist) < 2 or str(hist[0]["date"]) != target_date:
                continue

            curr_close = float(hist[0]["close"])
            prev_close = float(hist[1]["close"])
            curr_vol = int(hist[0]["volume"]) if hist[0]["volume"] is not None else 0
            if prev_close <= 0:
                continue
            pct = round(((curr_close - prev_close) / prev_close) * 100.0, 2)
            movers.append(
                {
                    "symbol": sym,
                    "name": meta["name"],
                    "sector": meta["sector"],
                    "close": round(curr_close, 2),
                    "pct_change": pct,
                    "volume": curr_vol,
                }
            )
            sector_moves.setdefault(meta["sector"], []).append(pct)

            prior_vols = [int(h["volume"]) for h in hist[1:] if h["volume"] is not None]
            if len(prior_vols) >= 5 and curr_vol > 0:
                avg_20d = sum(prior_vols) / len(prior_vols)
                if avg_20d > 0:
                    ratio = curr_vol / avg_20d
                    if ratio > 2.0:
                        unusual_candidates.append(
                            {
                                "symbol": sym,
                                "volume": curr_vol,
                                "avg_20d_volume": round(avg_20d, 0),
                                "ratio": round(ratio, 1),
                            }
                        )

    top_gainers = sorted(movers, key=lambda x: (-x["pct_change"], x["symbol"]))[:3]
    top_losers = sorted(movers, key=lambda x: (x["pct_change"], x["symbol"]))[:3]

    sector_avgs = [
        {
            "sector": sec,
            "avg_pct_change": round(sum(vals) / len(vals), 2),
            "count": len(vals),
        }
        for sec, vals in sector_moves.items()
        if vals
    ]
    best_sector = (
        max(sector_avgs, key=lambda x: (x["avg_pct_change"], x["sector"]))
        if sector_avgs
        else None
    )
    worst_sector = (
        min(sector_avgs, key=lambda x: (x["avg_pct_change"], x["sector"]))
        if sector_avgs
        else None
    )

    unusual_item = (
        max(unusual_candidates, key=lambda x: (x["ratio"], x["volume"]))
        if unusual_candidates
        else None
    )

    term = pick_term_of_day(target_date, glossary_csv=glossary_csv)

    return {
        "date": target_date,
        "prev_date": prev_date,
        "kse100": {
            "close": kse_close,
            "prev_close": kse_prev,
            "pct_change": kse_pct,
        },
        "top_gainers": top_gainers,
        "top_losers": top_losers,
        "best_sector": best_sector,
        "worst_sector": worst_sector,
        "unusual_volume": unusual_item,
        "term_of_the_day": {
            "term": term["term"],
            "definition": term["definition"],
            "status": term.get("status", "needs_human_review"),
        },
        "universe_covered": len(movers),
    }
