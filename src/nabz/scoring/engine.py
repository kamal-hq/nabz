"""Methodology v1.0 scoring engine reading all thresholds from config/scoring.yaml."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Any

import yaml

from nabz.db.schema import get_connection
from nabz.paths import CONFIG_DIR, DB_PATH


@dataclass
class PillarDetail:
    """Detailed calculation record for a single pillar."""

    name: str
    score: float | None
    formula: str
    inputs: dict[str, Any]
    notes: list[str] = field(default_factory=list)


@dataclass
class SnapshotResult:
    """Full scoring output and audit trail for one company."""

    symbol: str
    company_name: str
    sector: str
    as_of: str
    latest_fiscal_year: int | None
    source: str | None
    verified: bool
    is_financial_sector: bool
    pillars: dict[str, PillarDetail]
    total_score: float | None
    band: str
    methodology_version: str
    notes: list[str] = field(default_factory=list)


def load_scoring_config(config_path: Path | None = None) -> dict[str, Any]:
    """Load scoring thresholds and labels from config/scoring.yaml."""
    path = config_path or (CONFIG_DIR / "scoring.yaml")
    with path.open("r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def is_financial_sector(sector: str, config: dict[str, Any]) -> bool:
    """Return True if a PSX sector is excluded from v1.0 non-financial scoring."""
    sec_cfg = config["excluded_financial_sectors"]
    upper = sector.strip().upper()
    if upper in {s.upper() for s in sec_cfg.get("exact", [])}:
        return True
    low = sector.strip().lower()
    return any(kw.lower() in low for kw in sec_cfg.get("keywords", []))


def linear_score(value: float, best: float, worst: float) -> float:
    """Linearly interpolate value onto [0.0, 100.0] where best -> 100 and worst -> 0."""
    if best == worst:
        return 100.0 if value >= best else 0.0
    if best > worst:
        raw = (value - worst) / (best - worst) * 100.0
    else:
        raw = (worst - value) / (worst - best) * 100.0
    return round(max(0.0, min(100.0, raw)), 2)


def _compute_leverage(latest: dict[str, Any], cfg: dict[str, Any]) -> PillarDetail:
    lev_cfg = cfg["pillars"]["leverage"]
    debt = latest.get("total_debt")
    equity = latest.get("total_equity")
    inputs = {"total_debt": debt, "total_equity": equity}
    if debt is None or equity is None:
        return PillarDetail(
            name="Leverage",
            score=None,
            formula="total_debt / total_equity",
            inputs=inputs,
            notes=["Missing total_debt or total_equity."],
        )
    debt_f = float(debt)
    eq_f = float(equity)
    if eq_f <= 0:
        return PillarDetail(
            name="Leverage",
            score=0.0,
            formula="total_equity <= 0 -> 0.0",
            inputs=inputs,
            notes=["Negative or zero total_equity receives 0.0 leverage score."],
        )
    ratio = debt_f / eq_f
    score = linear_score(ratio, best=float(lev_cfg["best"]), worst=float(lev_cfg["worst"]))
    return PillarDetail(
        name="Leverage",
        score=score,
        formula=f"total_debt / total_equity = {debt_f:,.2f} / {eq_f:,.2f} = {ratio:.4f}x",
        inputs={**inputs, "debt_to_equity": round(ratio, 4)},
    )


def _compute_liquidity(latest: dict[str, Any], cfg: dict[str, Any]) -> PillarDetail:
    liq_cfg = cfg["pillars"]["liquidity"]
    ca = latest.get("current_assets")
    cl = latest.get("current_liabilities")
    inputs = {"current_assets": ca, "current_liabilities": cl}
    if ca is None or cl is None:
        return PillarDetail(
            name="Liquidity",
            score=None,
            formula="current_assets / current_liabilities",
            inputs=inputs,
            notes=["Missing current_assets or current_liabilities."],
        )
    ca_f = float(ca)
    cl_f = float(cl)
    if cl_f <= 0:
        if ca_f > 0:
            return PillarDetail(
                name="Liquidity",
                score=100.0,
                formula="current_liabilities <= 0 and current_assets > 0 -> 100.0",
                inputs=inputs,
                notes=["Zero/non-positive current_liabilities with positive current_assets."],
            )
        return PillarDetail(
            name="Liquidity",
            score=None,
            formula="current_assets / current_liabilities",
            inputs=inputs,
            notes=["Both current_assets and current_liabilities are non-positive."],
        )
    ratio = ca_f / cl_f
    score = linear_score(ratio, best=float(liq_cfg["best"]), worst=float(liq_cfg["worst"]))
    return PillarDetail(
        name="Liquidity",
        score=score,
        formula=f"current_assets / current_liabilities = {ca_f:,.2f} / {cl_f:,.2f} = {ratio:.4f}x",
        inputs={**inputs, "current_ratio": round(ratio, 4)},
    )


def _compute_profitability(latest: dict[str, Any], cfg: dict[str, Any]) -> PillarDetail:
    prof_cfg = cfg["pillars"]["profitability"]
    rev = latest.get("revenue")
    np_val = latest.get("net_profit")
    eq = latest.get("total_equity")
    inputs = {"revenue": rev, "net_profit": np_val, "total_equity": eq}
    notes: list[str] = []

    if rev is None or np_val is None or eq is None:
        return PillarDetail(
            name="Profitability",
            score=None,
            formula="0.5 * score(net_margin) + 0.5 * score(ROE)",
            inputs=inputs,
            notes=["Missing revenue, net_profit, or total_equity."],
        )

    rev_f = float(rev)
    np_f = float(np_val)
    eq_f = float(eq)

    if rev_f <= 0:
        return PillarDetail(
            name="Profitability",
            score=None,
            formula="net_profit / revenue (undefined when revenue <= 0)",
            inputs=inputs,
            notes=["Zero or negative revenue makes net margin undefined."],
        )

    net_margin = np_f / rev_f
    nm_score = linear_score(
        net_margin,
        best=float(prof_cfg["net_margin_best"]),
        worst=float(prof_cfg["net_margin_worst"]),
    )

    if eq_f <= 0:
        roe: float | None = None
        roe_score = 0.0
        notes.append("Negative or zero total_equity sets ROE sub-score to 0.0.")
    else:
        roe = np_f / eq_f
        roe_score = linear_score(
            roe,
            best=float(prof_cfg["roe_best"]),
            worst=float(prof_cfg["roe_worst"]),
        )

    score = round((nm_score + roe_score) / 2.0, 2)
    roe_str = f"{roe * 100:.2f}%" if roe is not None else "N/A (equity <= 0)"
    return PillarDetail(
        name="Profitability",
        score=score,
        formula=(
            f"avg(net_margin={net_margin * 100:.2f}% -> {nm_score}, "
            f"ROE={roe_str} -> {roe_score}) = {score}"
        ),
        inputs={
            **inputs,
            "net_margin": round(net_margin, 6),
            "roe": round(roe, 6) if roe is not None else None,
            "net_margin_score": nm_score,
            "roe_score": roe_score,
        },
        notes=notes,
    )


def _compute_trend(
    fin_by_year: dict[int, dict[str, Any]],
    latest_fy: int,
    cfg: dict[str, Any],
) -> PillarDetail:
    trend_cfg = cfg["pillars"]["trend"]
    window = int(trend_cfg["window_years"])
    cap = float(trend_cfg["loss_year_cap"])
    years_needed = [latest_fy - i for i in range(window, -1, -1)]
    profits = {yr: (fin_by_year.get(yr) or {}).get("net_profit") for yr in years_needed}

    if any(profits[yr] is None for yr in years_needed):
        missing = [str(yr) for yr in years_needed if profits[yr] is None]
        return PillarDetail(
            name="Trend",
            score=None,
            formula=f"{window}-year net profit CAGR ({years_needed[0]}..{latest_fy})",
            inputs={"profits_by_year": profits},
            notes=[f"Missing net_profit for fiscal year(s): {', '.join(missing)}."],
        )

    vals = [float(profits[yr]) for yr in years_needed]
    y_start = vals[0]
    y_end = vals[-1]
    has_loss = any(v <= 0 for v in vals)

    if y_end <= 0:
        return PillarDetail(
            name="Trend",
            score=0.0,
            formula=f"Latest year FY{latest_fy} net_profit <= 0 -> 0.0",
            inputs={"profits_by_year": profits},
            notes=["Loss in the latest fiscal year results in 0.0 trend score."],
        )

    if y_start <= 0:
        return PillarDetail(
            name="Trend",
            score=cap,
            formula=(
                f"Base year FY{years_needed[0]} <= 0 with turnaround to FY{latest_fy} > 0 "
                f"-> capped at {cap}"
            ),
            inputs={"profits_by_year": profits},
            notes=[
                f"Base year loss makes CAGR undefined; loss-year cap ({cap}) applied."
            ],
        )

    cagr = (y_end / y_start) ** (1.0 / window) - 1.0
    raw_score = linear_score(
        cagr,
        best=float(trend_cfg["cagr_best"]),
        worst=float(trend_cfg["cagr_worst"]),
    )
    notes: list[str] = []
    score = raw_score
    if has_loss and score > cap:
        score = cap
        notes.append(f"Intermediate loss year in window capped trend score at {cap}.")

    return PillarDetail(
        name="Trend",
        score=score,
        formula=(
            f"({y_end:,.2f} / {y_start:,.2f})^(1/{window}) - 1 = "
            f"{cagr * 100:.2f}% -> {score}"
        ),
        inputs={"profits_by_year": profits, "cagr": round(cagr, 6), "has_loss_year": has_loss},
        notes=notes,
    )


def score_company(
    symbol: str,
    name: str,
    sector: str,
    fin_rows: list[dict[str, Any]],
    as_of: str,
    config: dict[str, Any] | None = None,
) -> SnapshotResult:
    """Compute a transparent financial-health snapshot for a single company."""
    cfg = config or load_scoring_config()
    labels = cfg["bands"]["labels"]
    version = str(cfg["methodology_version"])

    if is_financial_sector(sector, cfg):
        empty_pillars = {
            k: PillarDetail(name=k.title(), score=None, formula="Excluded", inputs={})
            for k in ("leverage", "liquidity", "profitability", "trend")
        }
        return SnapshotResult(
            symbol=symbol,
            company_name=name,
            sector=sector,
            as_of=as_of,
            latest_fiscal_year=None,
            source=None,
            verified=False,
            is_financial_sector=True,
            pillars=empty_pillars,
            total_score=None,
            band=labels["not_scored_financial"],
            methodology_version=version,
            notes=[
                "Financial-sector entities (banks, insurers, investment firms) "
                "are excluded in v1.0 because standard debt/current-ratio rules do not apply."
            ],
        )

    fin_by_year = {int(r["fiscal_year"]): r for r in fin_rows}
    if not fin_by_year:
        empty_pillars = {
            k: PillarDetail(name=k.title(), score=None, formula="No financial rows", inputs={})
            for k in ("leverage", "liquidity", "profitability", "trend")
        }
        return SnapshotResult(
            symbol=symbol,
            company_name=name,
            sector=sector,
            as_of=as_of,
            latest_fiscal_year=None,
            source=None,
            verified=False,
            is_financial_sector=False,
            pillars=empty_pillars,
            total_score=None,
            band=labels["insufficient_data"],
            methodology_version=version,
            notes=["No annual financial rows found in fact_financials_annual."],
        )

    latest_fy = max(fin_by_year.keys())
    latest = fin_by_year[latest_fy]

    pillars = {
        "leverage": _compute_leverage(latest, cfg),
        "liquidity": _compute_liquidity(latest, cfg),
        "profitability": _compute_profitability(latest, cfg),
        "trend": _compute_trend(fin_by_year, latest_fy, cfg),
    }

    available_scores = [p.score for p in pillars.values() if p.score is not None]
    min_req = int(cfg["min_pillars_required"])

    if len(available_scores) < min_req:
        total_score: float | None = None
        band = labels["insufficient_data"]
        notes = [
            f"Only {len(available_scores)} of 4 pillars computable "
            f"(minimum {min_req} required)."
        ]
    else:
        total_score = round(sum(available_scores) / len(available_scores), 2)
        if total_score >= float(cfg["bands"]["healthy_min"]):
            band = labels["healthy"]
        elif total_score >= float(cfg["bands"]["mixed_min"]):
            band = labels["mixed"]
        else:
            band = labels["stretched"]
        notes = []

    return SnapshotResult(
        symbol=symbol,
        company_name=name,
        sector=sector,
        as_of=as_of,
        latest_fiscal_year=latest_fy,
        source=latest.get("source"),
        verified=bool(latest.get("verified", 0)),
        is_financial_sector=False,
        pillars=pillars,
        total_score=total_score,
        band=band,
        methodology_version=version,
        notes=notes,
    )


def get_latest_as_of(db_path: Path = DB_PATH) -> str:
    """Return latest trading date from SQLite or today's ISO date."""
    with get_connection(db_path) as conn:
        row = conn.execute("SELECT MAX(date) AS max_date FROM fact_price_daily").fetchone()
        if row and row["max_date"]:
            return str(row["max_date"])
        idx = conn.execute("SELECT MAX(date) AS max_date FROM fact_index_daily").fetchone()
        if idx and idx["max_date"]:
            return str(idx["max_date"])
    return date.today().isoformat()


def score_symbol_from_db(
    symbol: str,
    db_path: Path = DB_PATH,
    config_path: Path | None = None,
) -> SnapshotResult:
    """Fetch company and financials from SQLite and return SnapshotResult."""
    cfg = load_scoring_config(config_path)
    as_of = get_latest_as_of(db_path)
    with get_connection(db_path) as conn:
        comp = conn.execute(
            "SELECT symbol, name, sector FROM dim_company WHERE symbol = ?",
            (symbol.upper(),),
        ).fetchone()
        if comp is None:
            raise KeyError(f"Unknown symbol: {symbol}")
        fin_rows = [
            dict(r)
            for r in conn.execute(
                "SELECT * FROM fact_financials_annual WHERE symbol = ? ORDER BY fiscal_year DESC",
                (symbol.upper(),),
            ).fetchall()
        ]
    return score_company(
        symbol=str(comp["symbol"]),
        name=str(comp["name"]),
        sector=str(comp["sector"]),
        fin_rows=fin_rows,
        as_of=as_of,
        config=cfg,
    )


def score_universe(
    db_path: Path = DB_PATH,
    config_path: Path | None = None,
) -> int:
    """Compute and upsert fact_snapshot rows for every company in dim_company."""
    cfg = load_scoring_config(config_path)
    as_of = get_latest_as_of(db_path)
    with get_connection(db_path) as conn:
        companies = [
            dict(r)
            for r in conn.execute(
                "SELECT symbol, name, sector FROM dim_company ORDER BY symbol"
            ).fetchall()
        ]
        all_fins = [
            dict(r)
            for r in conn.execute(
                "SELECT * FROM fact_financials_annual ORDER BY symbol, fiscal_year DESC"
            ).fetchall()
        ]
        fins_by_sym: dict[str, list[dict[str, Any]]] = {}
        for fr in all_fins:
            fins_by_sym.setdefault(str(fr["symbol"]), []).append(fr)

        for comp in companies:
            sym = str(comp["symbol"])
            snap = score_company(
                symbol=sym,
                name=str(comp["name"]),
                sector=str(comp["sector"]),
                fin_rows=fins_by_sym.get(sym, []),
                as_of=as_of,
                config=cfg,
            )
            conn.execute(
                """
                INSERT INTO fact_snapshot (
                    symbol, as_of, leverage_score, liquidity_score,
                    profitability_score, trend_score, total_score, band,
                    methodology_version
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(symbol, as_of) DO UPDATE SET
                    leverage_score = excluded.leverage_score,
                    liquidity_score = excluded.liquidity_score,
                    profitability_score = excluded.profitability_score,
                    trend_score = excluded.trend_score,
                    total_score = excluded.total_score,
                    band = excluded.band,
                    methodology_version = excluded.methodology_version
                """,
                (
                    snap.symbol,
                    snap.as_of,
                    snap.pillars["leverage"].score,
                    snap.pillars["liquidity"].score,
                    snap.pillars["profitability"].score,
                    snap.pillars["trend"].score,
                    snap.total_score,
                    snap.band,
                    snap.methodology_version,
                ),
            )
        conn.commit()
    return len(companies)
