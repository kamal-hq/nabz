"""Data quality checks and coverage/todo Markdown report generation."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from pathlib import Path

from nabz.db.schema import get_connection
from nabz.paths import DB_PATH, DOCS_DIR

FINANCIAL_FIELDS = [
    "revenue",
    "net_profit",
    "total_assets",
    "total_liabilities",
    "total_equity",
    "current_assets",
    "current_liabilities",
    "total_debt",
]

FINANCIAL_SECTOR_KEYWORDS = (
    "bank",
    "insurance",
    "modaraba",
    "leasing",
    "securities",
    "mutual fund",
    "reit",
)


@dataclass(frozen=True)
class MoveFlag:
    """Single-day price move exceeding the threshold."""

    symbol: str
    date: str
    prev_close: float
    close: float
    pct_change: float


def _is_financial_sector(sector: str) -> bool:
    low = sector.lower()
    return any(k in low for k in FINANCIAL_SECTOR_KEYWORDS)


def analyze_quality(
    db_path: Path = DB_PATH,
    move_threshold: float = 0.40,
    target_fy_count: int = 5,
) -> dict[str, object]:
    """Run quality checks over SQLite tables without modifying any data."""
    with get_connection(db_path) as conn:
        companies = [
            dict(r)
            for r in conn.execute(
                "SELECT symbol, name, sector FROM dim_company ORDER BY symbol"
            ).fetchall()
        ]
        index_rows = [
            dict(r)
            for r in conn.execute(
                "SELECT index_name, date, close FROM fact_index_daily ORDER BY date"
            ).fetchall()
        ]
        price_rows = [
            dict(r)
            for r in conn.execute(
                "SELECT symbol, date, close, volume FROM fact_price_daily ORDER BY symbol, date"
            ).fetchall()
        ]
        fin_rows = [
            dict(r)
            for r in conn.execute(
                "SELECT * FROM fact_financials_annual ORDER BY symbol, fiscal_year DESC"
            ).fetchall()
        ]

    index_dates = sorted({r["date"] for r in index_rows if r["index_name"] == "KSE100"})
    all_years = sorted({int(r["fiscal_year"]) for r in fin_rows}, reverse=True)
    if all_years:
        max_fy = max(all_years)
    else:
        max_fy = date.today().year
    target_fys = [max_fy - i for i in range(target_fy_count)]

    prices_by_sym: dict[str, list[dict[str, object]]] = {}
    negatives = 0
    for pr in price_rows:
        if float(pr["close"]) < 0 or (pr["volume"] is not None and int(pr["volume"]) < 0):
            negatives += 1
        prices_by_sym.setdefault(str(pr["symbol"]), []).append(pr)

    fins_by_sym: dict[str, dict[int, dict[str, object]]] = {}
    for fr in fin_rows:
        fins_by_sym.setdefault(str(fr["symbol"]), {})[int(fr["fiscal_year"])] = fr

    move_flags: list[MoveFlag] = []
    per_symbol: list[dict[str, object]] = []
    manual_todos: list[dict[str, object]] = []

    for comp in companies:
        sym = str(comp["symbol"])
        sector = str(comp["sector"])
        s_prices = prices_by_sym.get(sym, [])
        dates = [str(p["date"]) for p in s_prices]
        min_date = dates[0] if dates else None
        max_date = dates[-1] if dates else None

        # Trading-day gaps relative to KSE100 calendar within symbol's active range
        if dates and index_dates:
            date_set = set(dates)
            expected = [d for d in index_dates if min_date <= d <= max_date]
            trading_gaps = len([d for d in expected if d not in date_set])
        else:
            trading_gaps = 0

        # Moves > 40%
        sym_moves = 0
        for idx in range(1, len(s_prices)):
            prev_c = float(s_prices[idx - 1]["close"])
            curr_c = float(s_prices[idx]["close"])
            if prev_c > 0:
                pct = (curr_c - prev_c) / prev_c
                if abs(pct) > move_threshold:
                    sym_moves += 1
                    move_flags.append(
                        MoveFlag(
                            symbol=sym,
                            date=str(s_prices[idx]["date"]),
                            prev_close=prev_c,
                            close=curr_c,
                            pct_change=pct,
                        )
                    )

        sym_fins = fins_by_sym.get(sym, {})
        present_fys = sorted(sym_fins.keys(), reverse=True)
        missing_fys = [fy for fy in target_fys if fy not in sym_fins]

        # Check field-level completeness across target_fys
        for fy in target_fys:
            row = sym_fins.get(fy)
            if row is None:
                missing_fields = list(FINANCIAL_FIELDS)
            else:
                missing_fields = [f for f in FINANCIAL_FIELDS if row.get(f) is None]
            if missing_fields:
                manual_todos.append(
                    {
                        "symbol": sym,
                        "name": comp["name"],
                        "sector": sector,
                        "is_financial": _is_financial_sector(sector),
                        "fiscal_year": fy,
                        "missing_fields": missing_fields,
                    }
                )

        latest_fy = present_fys[0] if present_fys else None
        bs_complete = False
        if latest_fy is not None:
            latest_row = sym_fins[latest_fy]
            bs_complete = all(
                latest_row.get(k) is not None
                for k in ("total_equity", "total_debt", "current_assets", "current_liabilities")
            )

        per_symbol.append(
            {
                "symbol": sym,
                "name": comp["name"],
                "sector": sector,
                "price_rows": len(s_prices),
                "min_date": min_date or "N/A",
                "max_date": max_date or "N/A",
                "trading_day_gaps": trading_gaps,
                "moves_over_40pct": sym_moves,
                "fin_years": present_fys,
                "missing_fin_years": missing_fys,
                "bs_complete_latest": bs_complete,
            }
        )

    return {
        "target_fys": target_fys,
        "index_rows": len(index_rows),
        "index_min_date": index_dates[0] if index_dates else "N/A",
        "index_max_date": index_dates[-1] if index_dates else "N/A",
        "total_price_rows": len(price_rows),
        "negative_rows": negatives,
        "move_flags": move_flags,
        "per_symbol": per_symbol,
        "manual_todos": manual_todos,
    }


def write_coverage_reports(
    db_path: Path = DB_PATH,
    docs_dir: Path = DOCS_DIR,
    duplicates_rejected: int = 0,
    negatives_rejected: int = 0,
) -> dict[str, object]:
    """Write docs/coverage.md and docs/manual_financials_todo.md."""
    report = analyze_quality(db_path=db_path)
    docs_dir.mkdir(parents=True, exist_ok=True)

    # 1. docs/coverage.md
    lines: list[str] = [
        "# Nabz Data Coverage & Quality Report",
        "",
        "Generated automatically from `data/nabz.db`. "
        "Missing data is shown as missing, never estimated.",
        "",
        "## Summary",
        f"- **Universe symbols**: {len(report['per_symbol'])}",
        f"- **Equity EOD price rows**: {report['total_price_rows']}",
        f"- **KSE-100 index rows**: {report['index_rows']} "
        f"({report['index_min_date']} to {report['index_max_date']})",
        f"- **Target fiscal years checked**: {', '.join(str(y) for y in report['target_fys'])}",
        f"- **Negative prices/volumes in DB**: {report['negative_rows']} "
        f"(rejected during load: {negatives_rejected})",
        f"- **Duplicate keys rejected during load**: {duplicates_rejected}",
        f"- **Daily moves > 40% flagged**: {len(report['move_flags'])} "
        "(reported only; raw prices are never altered)",
        "",
        "## Per-Symbol Coverage",
        "",
        "| Symbol | Sector | Price Rows | Date Range | Trading Gaps "
        "| >40% Moves | Fin Years | Missing FYs | Balance Sheet (Latest) |",
        "| --- | --- | ---: | --- | ---: | ---: | --- | --- | --- |",
    ]
    for s in report["per_symbol"]:
        fy_str = ", ".join(str(y) for y in s["fin_years"]) or "None"
        miss_str = ", ".join(str(y) for y in s["missing_fin_years"]) or "None"
        bs_str = "Complete" if s["bs_complete_latest"] else "Missing"
        dr = f"{s['min_date']} to {s['max_date']}" if s["price_rows"] else "N/A"
        lines.append(
            f"| {s['symbol']} | {s['sector']} | {s['price_rows']} | {dr} | "
            f"{s['trading_day_gaps']} | {s['moves_over_40pct']} | "
            f"{fy_str} | {miss_str} | {bs_str} |"
        )

    lines.extend(["", "## Flagged Daily Moves (> 40%)", ""])
    if report["move_flags"]:
        lines.extend(
            [
                "| Symbol | Date | Prev Close | Close | Daily Change |",
                "| --- | --- | ---: | ---: | ---: |",
            ]
        )
        for m in report["move_flags"]:
            lines.append(
                f"| {m.symbol} | {m.date} | {m.prev_close:.2f} | {m.close:.2f} | "
                f"{m.pct_change * 100:+.2f}% |"
            )
    else:
        lines.append("No single-day moves exceeding 40% were observed.")

    coverage_path = docs_dir / "coverage.md"
    coverage_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    # 2. docs/manual_financials_todo.md
    non_fin = [t for t in report["manual_todos"] if not t["is_financial"]]
    fin_sec = [t for t in report["manual_todos"] if t["is_financial"]]

    todo_lines: list[str] = [
        "# Manual Financials Entry Checklist",
        "",
        "Public company summary pages on PSX provide annual `Sales` (revenue) and "
        "`Profit after Taxation` (net profit) in **PKR thousands (`'000`)**, but do not "
        "publish full balance-sheet items (`total_assets`, `total_liabilities`, `total_equity`, "
        "`current_assets`, `current_liabilities`, `total_debt`).",
        "",
        "Fill missing fields in `data/seed/financials_seed.csv` "
        "(all monetary values in **PKR '000**) "
        "from audited annual reports, set `source` (e.g. `Annual Report FY2025`) and `verified=1`, "
        "then re-run `python -m nabz ingest` and `python -m nabz score`.",
        "",
        "## Priority 1 — Non-Financial Companies (Scored in v1.0)",
        "",
        "| Symbol | Sector | Fiscal Year | Missing Fields |",
        "| --- | --- | ---: | --- |",
    ]
    for item in non_fin:
        todo_lines.append(
            f"| {item['symbol']} | {item['sector']} | {item['fiscal_year']} | "
            f"{', '.join(item['missing_fields'])} |"
        )

    todo_lines.extend(
        [
            "",
            "## Priority 2 — Financial-Sector Companies (Excluded from v1.0 Scoring)",
            "",
            "| Symbol | Sector | Fiscal Year | Missing Fields |",
            "| --- | --- | ---: | --- |",
        ]
    )
    for item in fin_sec:
        todo_lines.append(
            f"| {item['symbol']} | {item['sector']} | {item['fiscal_year']} | "
            f"{', '.join(item['missing_fields'])} |"
        )

    todo_path = docs_dir / "manual_financials_todo.md"
    todo_path.write_text("\n".join(todo_lines) + "\n", encoding="utf-8")
    return report
