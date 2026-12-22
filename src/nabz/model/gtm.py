"""12-month GTM KPI model, sensitivity analysis, and Power BI CSV exports."""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Any

import yaml

from nabz.paths import CONFIG_DIR, EXPORTS_DIR


def load_assumptions(assumptions_path: Path | None = None) -> dict[str, Any]:
    """Load GTM model assumptions from config/assumptions.yaml."""
    path = assumptions_path or (CONFIG_DIR / "assumptions.yaml")
    with path.open("r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def simulate_scenario(
    scenario_name: str,
    cfg: dict[str, Any],
    conv_multiplier: float = 1.0,
    cac_override_multiplier: float = 1.0,
) -> dict[str, Any]:
    """Simulate 12-month subscriber funnel, revenue, costs, CAC, LTV, and break-even."""
    sc = cfg["scenarios"][scenario_name]
    horizon = int(cfg["horizon_months"])
    prices = cfg["prices_monthly_pkr"]
    fixed_cost = float(cfg["fixed_monthly_cost_pkr"])
    channels = cfg["channels"]

    growth = float(sc["monthly_free_growth_rate"])
    vol_mult = float(sc["channel_volume_multiplier"])
    cac_mult = float(sc["cac_multiplier"]) * cac_override_multiplier
    conv_f2s = float(sc["free_to_student_conv"]) * conv_multiplier
    conv_s2p = float(sc["student_to_pro_conv"]) * conv_multiplier
    churn_f = float(sc["churn_free"])
    churn_s = float(sc["churn_student"])
    churn_p = float(sc["churn_pro"])

    # Cohort expected LTV per acquired free subscriber (Markov expected lifetime revenue)
    p_reach_student = conv_f2s / (conv_f2s + churn_f) if (conv_f2s + churn_f) > 0 else 0.0
    p_reach_pro = (
        p_reach_student * (conv_s2p / (conv_s2p + churn_s))
        if (conv_s2p + churn_s) > 0
        else 0.0
    )
    ltv_student_part = p_reach_student * (float(prices["student"]) / max(churn_s, 1e-6))
    ltv_pro_part = p_reach_pro * (float(prices["pro"]) / max(churn_p, 1e-6))
    blended_ltv = round(ltv_student_part + ltv_pro_part, 2)

    free_subs = 0.0
    student_subs = 0.0
    pro_subs = 0.0
    cum_contribution = 0.0
    monthly_break_even: int | None = None
    cum_break_even: int | None = None

    monthly_rows: list[dict[str, Any]] = []

    for month in range(1, horizon + 1):
        new_free = 0.0
        acq_cost = 0.0
        for ch_cfg in channels.values():
            base_new = float(ch_cfg["base_monthly_new_free"])
            ch_new = base_new * vol_mult * ((1.0 + growth) ** (month - 1))
            ch_cac = float(ch_cfg["cac_pkr"]) * cac_mult
            new_free += ch_new
            acq_cost += ch_new * ch_cac

        # Apply monthly retention and conversions cleanly
        retained_free = free_subs * (1.0 - churn_f) + new_free
        retained_student = student_subs * (1.0 - churn_s)
        retained_pro = pro_subs * (1.0 - churn_p)

        f2s = retained_free * min(conv_f2s, 1.0)
        s2p = retained_student * min(conv_s2p, 1.0)

        free_subs = max(0.0, retained_free - f2s)
        student_subs = max(0.0, retained_student + f2s - s2p)
        pro_subs = max(0.0, retained_pro + s2p)
        total_subs = free_subs + student_subs + pro_subs

        student_rev = round(student_subs * float(prices["student"]), 2)
        pro_rev = round(pro_subs * float(prices["pro"]), 2)
        total_rev = round(student_rev + pro_rev, 2)

        acq_cost_r = round(acq_cost, 2)
        fixed_cost_r = round(fixed_cost, 2)
        total_cost = round(acq_cost_r + fixed_cost_r, 2)
        contribution = round(total_rev - total_cost, 2)
        cum_contribution = round(cum_contribution + contribution, 2)

        blended_cac = round(acq_cost_r / new_free, 2) if new_free > 0 else 0.0
        ltv_cac = round(blended_ltv / blended_cac, 2) if blended_cac > 0 else 0.0

        if monthly_break_even is None and contribution >= 0:
            monthly_break_even = month
        if cum_break_even is None and cum_contribution >= 0:
            cum_break_even = month

        monthly_rows.append(
            {
                "scenario": scenario_name,
                "month": month,
                "new_free_subs": round(new_free, 2),
                "free_subs": round(free_subs, 2),
                "student_subs": round(student_subs, 2),
                "pro_subs": round(pro_subs, 2),
                "total_subs": round(total_subs, 2),
                "student_revenue_pkr": student_rev,
                "pro_revenue_pkr": pro_rev,
                "total_revenue_pkr": total_rev,
                "acquisition_cost_pkr": acq_cost_r,
                "fixed_cost_pkr": fixed_cost_r,
                "total_cost_pkr": total_cost,
                "contribution_pkr": contribution,
                "cumulative_contribution_pkr": cum_contribution,
                "blended_cac_pkr": blended_cac,
                "blended_ltv_pkr": blended_ltv,
                "ltv_cac_ratio": ltv_cac,
            }
        )

    final_row = monthly_rows[-1]
    return {
        "scenario": scenario_name,
        "description": sc.get("description", ""),
        "break_even_month": monthly_break_even,
        "cumulative_break_even_month": cum_break_even,
        "m12_total_subs": final_row["total_subs"],
        "m12_total_revenue_pkr": final_row["total_revenue_pkr"],
        "m12_ltv_cac_ratio": final_row["ltv_cac_ratio"],
        "monthly": monthly_rows,
    }


def build_sensitivity_table(cfg: dict[str, Any]) -> list[dict[str, Any]]:
    """Run a 3x3 sensitivity table on the base scenario (conversion & CAC +-25%)."""
    deltas = [-0.25, 0.0, 0.25]
    rows: list[dict[str, Any]] = []
    for conv_d in deltas:
        for cac_d in deltas:
            sim = simulate_scenario(
                "base",
                cfg,
                conv_multiplier=1.0 + conv_d,
                cac_override_multiplier=1.0 + cac_d,
            )
            m12 = sim["monthly"][-1]
            rows.append(
                {
                    "scenario": "base",
                    "conversion_delta_pct": int(conv_d * 100),
                    "cac_delta_pct": int(cac_d * 100),
                    "m12_total_revenue_pkr": m12["total_revenue_pkr"],
                    "m12_contribution_pkr": m12["contribution_pkr"],
                    "blended_cac_pkr": m12["blended_cac_pkr"],
                    "blended_ltv_pkr": m12["blended_ltv_pkr"],
                    "ltv_cac_ratio": m12["ltv_cac_ratio"],
                    "break_even_month": sim["break_even_month"] or "",
                }
            )
    return rows


def flatten_assumptions(cfg: dict[str, Any]) -> list[dict[str, Any]]:
    """Flatten assumptions.yaml into tidy long-format rows for Power BI."""
    status_label = str(cfg.get("status", "Benchmarked"))
    rows: list[dict[str, Any]] = [
        {
            "scope": "global",
            "group": "horizon",
            "parameter": "horizon_months",
            "value": cfg["horizon_months"],
            "unit": "months",
            "status": status_label,
        },
        {
            "scope": "global",
            "group": "audience",
            "parameter": "addressable_audience",
            "value": cfg["addressable_audience_pkr_students_analysts"],
            "unit": "people",
            "status": status_label,
        },
        {
            "scope": "global",
            "group": "cost",
            "parameter": "fixed_monthly_cost_pkr",
            "value": cfg["fixed_monthly_cost_pkr"],
            "unit": "PKR",
            "status": status_label,
        },
    ]
    for tier, price in cfg["prices_monthly_pkr"].items():
        rows.append(
            {
                "scope": "global",
                "group": "pricing",
                "parameter": f"price_{tier}",
                "value": price,
                "unit": "PKR/month",
                "status": status_label,
            }
        )
    for ch, ch_vals in cfg["channels"].items():
        for k, v in ch_vals.items():
            rows.append(
                {
                    "scope": f"channel:{ch}",
                    "group": "channels",
                    "parameter": k,
                    "value": v,
                    "unit": "PKR_or_subs",
                    "status": status_label,
                }
            )
    for sc_name, sc_vals in cfg["scenarios"].items():
        for k, v in sc_vals.items():
            if k == "description":
                continue
            rows.append(
                {
                    "scope": sc_name,
                    "group": "scenario",
                    "parameter": k,
                    "value": v,
                    "unit": "rate_or_mult",
                    "status": status_label,
                }
            )
    return rows


def _write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        return
    fieldnames = list(rows[0].keys())
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def run_gtm_model(
    assumptions_path: Path | None = None,
    exports_dir: Path = EXPORTS_DIR,
) -> dict[str, Any]:
    """Run all 3 scenarios + sensitivity and export Power BI CSVs."""
    cfg = load_assumptions(assumptions_path)
    status_label = str(cfg.get("status", "Benchmarked"))
    fact_monthly: list[dict[str, Any]] = []
    dim_scenario: list[dict[str, Any]] = []

    for sc_name in ("conservative", "base", "optimistic"):
        sim = simulate_scenario(sc_name, cfg)
        fact_monthly.extend(sim["monthly"])
        dim_scenario.append(
            {
                "scenario": sim["scenario"],
                "description": sim["description"],
                "break_even_month": sim["break_even_month"] or "",
                "cumulative_break_even_month": sim["cumulative_break_even_month"] or "",
                "m12_total_subs": sim["m12_total_subs"],
                "m12_total_revenue_pkr": sim["m12_total_revenue_pkr"],
                "m12_ltv_cac_ratio": sim["m12_ltv_cac_ratio"],
                "status": status_label,
            }
        )

    sensitivity_rows = build_sensitivity_table(cfg)
    assumptions_rows = flatten_assumptions(cfg)

    _write_csv(exports_dir / "fact_monthly.csv", fact_monthly)
    _write_csv(exports_dir / "dim_scenario.csv", dim_scenario)
    _write_csv(exports_dir / "assumptions_long.csv", assumptions_rows)
    _write_csv(exports_dir / "sensitivity.csv", sensitivity_rows)

    return {
        "monthly_rows": len(fact_monthly),
        "scenarios": len(dim_scenario),
        "assumptions_rows": len(assumptions_rows),
        "sensitivity_rows": len(sensitivity_rows),
    }
