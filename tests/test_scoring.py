"""Phase 3 tests: scoring engine golden cases, edge cases, and CLI explain."""

from __future__ import annotations

from pathlib import Path

from nabz.ingest.loader import load_financials
from nabz.scoring.engine import linear_score, load_scoring_config, score_company, score_universe
from nabz.scoring.explain import format_explanation


def _fin_series(
    profits: dict[int, float | None],
    symbol: str = "TEST",
    revenue: float | None = 100_000.0,
    total_equity: float | None = 80_000.0,
    total_debt: float | None = 30_000.0,
    current_assets: float | None = 45_000.0,
    current_liabilities: float | None = 25_000.0,
) -> list[dict[str, object]]:
    latest_fy = max(profits.keys())
    rows: list[dict[str, object]] = []
    for fy, np_val in sorted(profits.items(), reverse=True):
        is_latest = fy == latest_fy
        rows.append(
            {
                "symbol": symbol,
                "fiscal_year": fy,
                "revenue": revenue if is_latest else 90_000.0,
                "net_profit": np_val,
                "total_assets": None,
                "total_liabilities": None,
                "total_equity": total_equity if is_latest else None,
                "current_assets": current_assets if is_latest else None,
                "current_liabilities": current_liabilities if is_latest else None,
                "total_debt": total_debt if is_latest else None,
                "source": "Unit test fixture",
                "verified": 1,
            }
        )
    return rows


def test_linear_score_boundaries() -> None:
    assert linear_score(0.25, best=0.25, worst=2.0) == 100.0
    assert linear_score(0.10, best=0.25, worst=2.0) == 100.0
    assert linear_score(2.0, best=0.25, worst=2.0) == 0.0
    assert linear_score(3.5, best=0.25, worst=2.0) == 0.0
    assert linear_score(2.0, best=2.0, worst=0.6) == 100.0
    assert linear_score(0.6, best=2.0, worst=0.6) == 0.0
    assert linear_score(1.3, best=2.0, worst=0.6) == 50.0


def test_golden_healthy_worked_example() -> None:
    # Matches the exact worked example in METHODOLOGY.md
    rows = _fin_series(
        profits={2022: 10_000.0, 2023: 11_500.0, 2024: 13_000.0, 2025: 15_000.0},
        revenue=100_000.0,
        total_equity=80_000.0,
        total_debt=30_000.0,
        current_assets=45_000.0,
        current_liabilities=25_000.0,
    )
    snap = score_company("LUCK", "Lucky Cement", "CEMENT", rows, "2026-12-15")
    assert snap.pillars["leverage"].score == 92.86
    assert snap.pillars["liquidity"].score == 85.71
    assert snap.pillars["profitability"].score == 75.0
    assert snap.pillars["trend"].score == 98.24
    assert snap.total_score == 87.95
    assert snap.band == "Healthy"


def test_golden_mixed_and_stretched() -> None:
    # Mixed: D/E = 1.125 (50.0), CR = 1.30 (50.0), NM = 10% (50), ROE = 12.5% (50) -> 50.0
    mixed_rows = _fin_series(
        profits={2022: 10_000.0, 2023: 10_000.0, 2024: 10_000.0, 2025: 10_000.0},
        revenue=100_000.0,
        total_equity=80_000.0,
        total_debt=90_000.0,
        current_assets=32_500.0,
        current_liabilities=25_000.0,
    )
    mixed = score_company("MIX", "Mixed Co", "CEMENT", mixed_rows, "2026-12-15")
    assert mixed.pillars["leverage"].score == 50.0
    assert mixed.pillars["liquidity"].score == 50.0
    assert mixed.pillars["profitability"].score == 50.0
    assert mixed.pillars["trend"].score == 50.0
    assert mixed.total_score == 50.0
    assert mixed.band == "Mixed"

    # Stretched: high debt, low liquidity, shrinking earnings
    stretched_rows = _fin_series(
        profits={2022: 20_000.0, 2023: 15_000.0, 2024: 10_000.0, 2025: 2_000.0},
        revenue=100_000.0,
        total_equity=20_000.0,
        total_debt=50_000.0,
        current_assets=12_000.0,
        current_liabilities=20_000.0,
    )
    stretched = score_company("STR", "Stretched Co", "REFINERY", stretched_rows, "2026-12-15")
    assert stretched.pillars["leverage"].score == 0.0
    assert stretched.pillars["liquidity"].score == 0.0
    assert stretched.pillars["trend"].score == 0.0
    assert stretched.total_score is not None and stretched.total_score < 50.0
    assert stretched.band == "Stretched"


def test_three_of_four_pillars_computable_still_scores() -> None:
    # Missing 2022 net_profit -> trend is None, other 3 pillars computable -> scores
    rows = _fin_series(
        profits={2023: 12_000.0, 2024: 13_000.0, 2025: 15_000.0},
        revenue=100_000.0,
        total_equity=80_000.0,
        total_debt=20_000.0,  # D/E = 0.25 -> 100.0
        current_assets=50_000.0,
        current_liabilities=25_000.0,  # CR = 2.0 -> 100.0
    )
    snap = score_company("THREE", "Three Pillar Co", "FERTILIZER", rows, "2026-12-15")
    assert snap.pillars["trend"].score is None
    assert snap.total_score is not None
    assert snap.band == "Healthy"


def test_insufficient_data_when_fewer_than_three_pillars() -> None:
    rows = _fin_series(
        profits={2022: 10_000.0, 2023: 11_000.0, 2024: 12_000.0, 2025: 13_000.0},
        revenue=100_000.0,
        total_equity=None,
        total_debt=None,
        current_assets=None,
        current_liabilities=None,
    )
    snap = score_company("INSUF", "Incomplete Co", "CEMENT", rows, "2026-12-15")
    assert snap.pillars["trend"].score is not None
    assert snap.pillars["leverage"].score is None
    assert snap.total_score is None
    assert snap.band == "Insufficient Data"


def test_financial_sector_excluded() -> None:
    rows = _fin_series(profits={2022: 100.0, 2023: 110.0, 2024: 120.0, 2025: 130.0})
    snap = score_company("HBL", "Habib Bank", "COMMERCIAL BANKS", rows, "2026-12-15")
    assert snap.is_financial_sector is True
    assert snap.total_score is None
    assert snap.band == "Not Scored (Financial Sector)"


def test_negative_equity_and_zero_revenue() -> None:
    rows_neg_eq = _fin_series(
        profits={2022: 100.0, 2023: 100.0, 2024: 100.0, 2025: 20.0},
        revenue=100.0,
        total_equity=-50.0,
        total_debt=200.0,
        current_assets=50.0,
        current_liabilities=50.0,
    )
    s1 = score_company("NEGEQ", "Neg Equity Co", "CEMENT", rows_neg_eq, "2026-12-15")
    assert s1.pillars["leverage"].score == 0.0
    assert s1.pillars["profitability"].score == 50.0  # NM=20%->100, ROE=0 -> avg 50

    rows_zero_rev = _fin_series(
        profits={2022: 100.0, 2023: 100.0, 2024: 100.0, 2025: 10.0},
        revenue=0.0,
        total_equity=100.0,
        total_debt=25.0,
        current_assets=100.0,
        current_liabilities=50.0,
    )
    s2 = score_company("ZREV", "Zero Rev Co", "CEMENT", rows_zero_rev, "2026-12-15")
    assert s2.pillars["profitability"].score is None


def test_trend_loss_year_caps_and_latest_loss() -> None:
    # Intermediate loss caps otherwise >15% CAGR at 40.0
    rows_mid_loss = _fin_series(
        profits={2022: 100.0, 2023: -20.0, 2024: 120.0, 2025: 200.0},
    )
    s_mid = score_company("MID", "Mid Loss Co", "CEMENT", rows_mid_loss, "2026-12-15")
    assert s_mid.pillars["trend"].score == 40.0

    # Turnaround from base-year loss caps at 40.0
    rows_base_loss = _fin_series(
        profits={2022: -50.0, 2023: 50.0, 2024: 100.0, 2025: 150.0},
    )
    s_base = score_company("BASE", "Base Loss Co", "CEMENT", rows_base_loss, "2026-12-15")
    assert s_base.pillars["trend"].score == 40.0

    # Latest year loss -> 0.0
    rows_latest_loss = _fin_series(
        profits={2022: 100.0, 2023: 110.0, 2024: 120.0, 2025: -10.0},
    )
    s_latest = score_company("LAST", "Latest Loss Co", "CEMENT", rows_latest_loss, "2026-12-15")
    assert s_latest.pillars["trend"].score == 0.0


def test_score_universe_and_explain_cli(tmp_db: Path) -> None:
    load_financials(
        _fin_series(
            profits={2022: 10_000.0, 2023: 11_500.0, 2024: 13_000.0, 2025: 15_000.0},
            symbol="LUCK",
            revenue=100_000.0,
            total_equity=80_000.0,
            total_debt=30_000.0,
            current_assets=45_000.0,
            current_liabilities=25_000.0,
        ),
        db_path=tmp_db,
    )
    cfg = load_scoring_config()
    assert cfg["methodology_version"] == "1.0"
    count = score_universe(db_path=tmp_db)
    assert count == 3

    luck_exp = format_explanation("LUCK", db_path=tmp_db)
    assert "Lucky Cement Limited" in luck_exp
    assert "87.95" in luck_exp
    assert "Educational information only." in luck_exp
    hbl_exp = format_explanation("HBL", db_path=tmp_db)
    assert "Not Scored (Financial Sector)" in hbl_exp
