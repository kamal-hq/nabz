"""Deterministic WhatsApp-ready brief template renderer (<=150 words, no tables)."""

from __future__ import annotations

from typing import Any

DISCLAIMER = "Educational information only. Not investment advice. Not a credit rating."


def format_volume(vol: int | float) -> str:
    """Format share volume concisely for WhatsApp."""
    v = float(vol)
    if v >= 1_000_000:
        return f"{v / 1_000_000:.2f}M"
    if v >= 1_000:
        return f"{v / 1_000:.1f}K"
    return f"{int(round(v))}"


def _fmt_pct(pct: float) -> str:
    return f"{pct:+.2f}%"


def render_brief_template(facts: dict[str, Any]) -> str:
    """Render a neutral, short-line WhatsApp market brief from facts.json."""
    kse = facts["kse100"]
    gainers = ", ".join(
        f"{g['symbol']} {_fmt_pct(g['pct_change'])} ({format_volume(g['volume'])})"
        for g in facts.get("top_gainers", [])
    )
    losers = ", ".join(
        f"{item['symbol']} {_fmt_pct(item['pct_change'])} ({format_volume(item['volume'])})"
        for item in facts.get("top_losers", [])
    )

    lines: list[str] = [
        f"Nabz PSX Brief - {facts['date']}",
        f"KSE-100: {kse['close']:,.2f} ({_fmt_pct(kse['pct_change'])})",
        f"Top gainers: {gainers}" if gainers else "Top gainers: None",
        f"Top losers: {losers}" if losers else "Top losers: None",
    ]

    best = facts.get("best_sector")
    worst = facts.get("worst_sector")
    if best and worst:
        lines.append(
            f"Sectors: {best['sector'].title()} {_fmt_pct(best['avg_pct_change'])}; "
            f"{worst['sector'].title()} {_fmt_pct(worst['avg_pct_change'])}"
        )

    unusual = facts.get("unusual_volume")
    if unusual:
        lines.append(
            f"Volume spike: {unusual['symbol']} traded {unusual['ratio']:.1f}x 20d avg "
            f"({format_volume(unusual['volume'])})"
        )

    term = facts["term_of_the_day"]
    lines.append(f"Term: {term['term']} - {term['definition']}")
    lines.append(DISCLAIMER)
    return "\n".join(lines)
