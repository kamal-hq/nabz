"""Human-readable calculation explainer for `python -m nabz explain SYMBOL`."""

from __future__ import annotations

from pathlib import Path

from nabz.paths import DB_PATH
from nabz.scoring.engine import score_symbol_from_db


def format_explanation(
    symbol: str,
    db_path: Path = DB_PATH,
    config_path: Path | None = None,
) -> str:
    """Format full inputs, formula steps, pillar scores, and band for CLI output."""
    res = score_symbol_from_db(symbol=symbol, db_path=db_path, config_path=config_path)
    lines: list[str] = [
        f"=== Nabz Financial-Health Snapshot: {res.symbol} ({res.company_name}) ===",
        f"Sector:              {res.sector}",
        f"As-of Date:          {res.as_of}",
        f"Methodology Version: {res.methodology_version}",
        f"Latest Fiscal Year:  {res.latest_fiscal_year or 'N/A'}",
        f"Source:              {res.source or 'N/A'} (verified={res.verified})",
        "",
    ]

    if res.is_financial_sector:
        lines.append(f"Total Score: N/A | Band: {res.band}")
        for note in res.notes:
            lines.append(f"Reason: {note}")
        lines.append("")
        lines.append("Educational information only. Not investment advice. Not a credit rating.")
        return "\n".join(lines)

    lines.append("Pillars (equal weight 25% each):")
    for key in ("leverage", "liquidity", "profitability", "trend"):
        p = res.pillars[key]
        score_str = f"{p.score:.2f}" if p.score is not None else "Missing"
        lines.append(f"  - {p.name:<14} Score: {score_str:<8} | Formula: {p.formula}")
        lines.append(f"    Inputs: {p.inputs}")
        for note in p.notes:
            lines.append(f"    Note: {note}")

    total_str = f"{res.total_score:.2f}" if res.total_score is not None else "N/A"
    lines.extend(
        [
            "",
            f"Total Score: {total_str} | Band: {res.band}",
        ]
    )
    for note in res.notes:
        lines.append(f"Note: {note}")
    lines.append("")
    lines.append("Educational information only. Not investment advice. Not a credit rating.")
    return "\n".join(lines)
