"""Pipeline entrypoints for daily brief generation and backfilling."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from nabz.brief.card import render_brief_card
from nabz.brief.facts import build_daily_facts, get_available_trading_dates
from nabz.brief.llm import generate_brief_text
from nabz.brief.validator import validate_brief
from nabz.paths import BRIEFS_DIR, DB_PATH


def generate_brief_for_date(
    target_date: str | None = None,
    llm: str = "none",
    db_path: Path = DB_PATH,
    briefs_dir: Path = BRIEFS_DIR,
) -> dict[str, Any]:
    """Generate facts.json, validated .txt brief, and 1080x1080 .png card for one date."""
    facts = build_daily_facts(target_date=target_date, db_path=db_path)
    brief_date = str(facts["date"])
    text, used_llm, notes = generate_brief_text(facts, llm=llm)

    ok, errors = validate_brief(text, facts)
    if not ok:
        raise ValueError(f"Generated template brief failed validation for {brief_date}: {errors}")

    briefs_dir.mkdir(parents=True, exist_ok=True)
    facts_path = briefs_dir / f"{brief_date}_facts.json"
    txt_path = briefs_dir / f"{brief_date}.txt"
    png_path = briefs_dir / f"{brief_date}.png"

    facts_path.write_text(json.dumps(facts, indent=2), encoding="utf-8")
    txt_path.write_text(text + "\n", encoding="utf-8")
    render_brief_card(facts, png_path)

    return {
        "date": brief_date,
        "used_llm": used_llm,
        "notes": notes,
        "facts_path": str(facts_path),
        "txt_path": str(txt_path),
        "png_path": str(png_path),
    }


def run_brief_cli(
    date: str | None = None,
    backfill: int = 0,
    llm: str = "none",
    db_path: Path = DB_PATH,
    briefs_dir: Path = BRIEFS_DIR,
) -> int:
    """CLI handler for `python -m nabz brief`."""
    if backfill > 0:
        dates = get_available_trading_dates(limit=backfill, db_path=db_path)
        for d in dates:
            res = generate_brief_for_date(
                target_date=d, llm=llm, db_path=db_path, briefs_dir=briefs_dir
            )
            print(f"Generated brief for {res['date']}: {res['txt_path']} & {res['png_path']}")
        print(f"Backfilled {len(dates)} trading days into {briefs_dir}.")
        return 0

    res = generate_brief_for_date(
        target_date=date, llm=llm, db_path=db_path, briefs_dir=briefs_dir
    )
    print(Path(res["txt_path"]).read_text(encoding="utf-8"))
    return 0
