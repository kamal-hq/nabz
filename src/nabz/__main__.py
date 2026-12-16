"""CLI entry point for Nabz (`python -m nabz ...`)."""

from __future__ import annotations

import argparse
import sys

from dotenv import load_dotenv

from nabz.db.schema import init_db


def build_parser() -> argparse.ArgumentParser:
    """Create the top-level CLI argument parser."""
    parser = argparse.ArgumentParser(
        prog="nabz",
        description="Nabz — Pakistan-focused PSX market intelligence MVP CLI",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("init", help="Initialize SQLite database and seed universe")

    ingest_p = sub.add_parser("ingest", help="Ingest PSX EOD prices, index, and financials")
    ingest_p.add_argument("--no-cache", action="store_true", help="Ignore disk HTTP cache")

    sub.add_parser("score", help="Compute company financial-health snapshots")

    explain_p = sub.add_parser("explain", help="Explain financial-health score for a symbol")
    explain_p.add_argument("symbol", help="PSX ticker symbol (e.g., LUCK)")

    brief_p = sub.add_parser("brief", help="Generate daily market brief and 1080x1080 card")
    brief_p.add_argument("--date", help="Target trading date YYYY-MM-DD (default: latest)")
    brief_p.add_argument("--backfill", type=int, default=0, help="Backfill last N trading days")
    brief_p.add_argument("--llm", choices=["none", "gemini"], default="none")

    sub.add_parser("build-site", help="Build static website and UTM links")
    sub.add_parser("model", help="Run 12-month GTM KPI model and export CSVs")
    sub.add_parser("lint-copy", help="Run public-copy lint across site and briefs")

    return parser


def main(argv: list[str] | None = None) -> int:
    """Run the Nabz CLI."""
    load_dotenv()
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "init":
        result = init_db()
        print(
            f"Database initialized. Applied migrations: {result['applied_migrations']}. "
            f"Seeded companies: {result['seeded_companies']}."
        )
        return 0

    if args.command == "ingest":
        from nabz.ingest.psx import run_ingestion

        summary = run_ingestion(use_cache=not args.no_cache)
        print(summary)
        return 0

    if args.command == "score":
        from nabz.scoring.engine import score_universe

        count = score_universe()
        print(f"Scored/updated {count} universe snapshots.")
        return 0

    if args.command == "explain":
        from nabz.scoring.explain import format_explanation

        print(format_explanation(args.symbol.upper()))
        return 0

    if args.command == "brief":
        from nabz.brief.pipeline import run_brief_cli

        return run_brief_cli(date=args.date, backfill=args.backfill, llm=args.llm)

    if args.command == "build-site":
        from nabz.site.builder import build_site

        stats = build_site()
        print(f"Built static site: {stats}")
        return 0

    if args.command == "model":
        from nabz.model.gtm import run_gtm_model

        stats = run_gtm_model()
        print(f"GTM model exported: {stats}")
        return 0

    if args.command == "lint-copy":
        from nabz.lint import run_public_copy_lint

        violations = run_public_copy_lint()
        if violations:
            for v in violations:
                print(f"VIOLATION: {v}", file=sys.stderr)
            return 1
        print("Public-copy lint passed with 0 violations.")
        return 0

    parser.print_help()
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
