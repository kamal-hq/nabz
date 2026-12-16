"""Phase 6 tests: GTM KPI accounting identities, scenario order, sensitivity, and CSV exports."""

from __future__ import annotations

import csv
from pathlib import Path

from nabz.model.gtm import (
    build_sensitivity_table,
    load_assumptions,
    run_gtm_model,
    simulate_scenario,
)


def test_gtm_accounting_identities_and_scenario_order() -> None:
    cfg = load_assumptions()
    sims = {name: simulate_scenario(name, cfg) for name in ("conservative", "base", "optimistic")}

    for _name, sim in sims.items():
        assert len(sim["monthly"]) == 12
        running_cum = 0.0
        for row in sim["monthly"]:
            assert abs(
                row["total_subs"] - (row["free_subs"] + row["student_subs"] + row["pro_subs"])
            ) < 0.05
            assert abs(
                row["total_revenue_pkr"] - (row["student_revenue_pkr"] + row["pro_revenue_pkr"])
            ) < 0.05
            assert abs(
                row["total_cost_pkr"] - (row["acquisition_cost_pkr"] + row["fixed_cost_pkr"])
            ) < 0.05
            assert abs(
                row["contribution_pkr"] - (row["total_revenue_pkr"] - row["total_cost_pkr"])
            ) < 0.05
            running_cum += row["contribution_pkr"]
            assert abs(row["cumulative_contribution_pkr"] - running_cum) < 0.1
            if row["blended_cac_pkr"] > 0:
                assert abs(
                    row["ltv_cac_ratio"] - (row["blended_ltv_pkr"] / row["blended_cac_pkr"])
                ) < 0.05

    assert sims["conservative"]["m12_total_subs"] < sims["base"]["m12_total_subs"]
    assert sims["base"]["m12_total_subs"] < sims["optimistic"]["m12_total_subs"]
    assert sims["conservative"]["m12_total_revenue_pkr"] < sims["base"]["m12_total_revenue_pkr"]
    assert sims["base"]["m12_total_revenue_pkr"] < sims["optimistic"]["m12_total_revenue_pkr"]


def test_sensitivity_direction_and_csv_exports(tmp_path: Path) -> None:
    cfg = load_assumptions()
    sens = build_sensitivity_table(cfg)
    assert len(sens) == 9
    by_key = {(r["conversion_delta_pct"], r["cac_delta_pct"]): r for r in sens}
    assert by_key[(25, -25)]["ltv_cac_ratio"] > by_key[(0, 0)]["ltv_cac_ratio"]
    assert by_key[(-25, 25)]["ltv_cac_ratio"] < by_key[(0, 0)]["ltv_cac_ratio"]

    stats = run_gtm_model(exports_dir=tmp_path)
    assert stats["monthly_rows"] == 36
    assert stats["scenarios"] == 3
    assert stats["sensitivity_rows"] == 9
    expected_files = (
        "fact_monthly.csv",
        "dim_scenario.csv",
        "assumptions_long.csv",
        "sensitivity.csv",
    )
    for fname in expected_files:
        fpath = tmp_path / fname
        assert fpath.exists()
        with fpath.open("r", encoding="utf-8", newline="") as f:
            rows = list(csv.DictReader(f))
            assert len(rows) > 0
