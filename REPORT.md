# Nabz MVP — Build & Verification Report

**Educational information only. Not investment advice. Not a credit rating.**

---

## 1. What Was Built

Nabz is a reproducible Python 3.12 + SQLite + static-site portfolio MVP covering all five planned pillars:

1. **Universe & SQLite Database (`src/nabz/db/`)**: Plain SQL migration (`001_init.sql`), idempotent `python -m nabz init`, foreign keys and non-negative `CHECK` constraints, and the live KSE-30 universe (`data/seed/universe.csv`, 30 constituents with official PSX sectors).
2. **Polite PSX Ingestion & Quality Checks (`src/nabz/ingest/`)**: `PoliteClient` respecting `robots.txt`, throttling at `>= 1.05s` (`<= 1 req/s`), caching raw responses under `data/raw/`, and sending a descriptive `User-Agent`. Backfilled 5 years of EOD equity prices and KSE-100 index history, parsed 4-year annual income-statement highlights from PSX company pages into `data/seed/financials_seed.csv`, and generated `docs/coverage.md` and `docs/manual_financials_todo.md`.
3. **Scoring Engine v1.0 (`src/nabz/scoring/`, `config/scoring.yaml`, `METHODOLOGY.md`)**: Config-driven 4-pillar model (`Leverage`, `Liquidity`, `Profitability`, `Trend`) with linear interpolation, explicit edge-case handling (negative equity, zero revenue, loss-year trend caps, financial-sector exclusion), `python -m nabz explain SYMBOL`, and golden/edge-case tests.
4. **Daily Market Brief Generator & Data Cards (`src/nabz/brief/`, `data/seed/glossary.csv`)**: Builds `facts.json` strictly from SQLite, renders `<= 150`-word WhatsApp briefs (no tables, neutral tone, disclaimer), enforces strict output validation (word limit, disclaimer, no recommendation words, no vendor/agency names, every number & ticker traced to `facts.json`), supports optional `--llm gemini` with automatic template fallback, renders 1080×1080 PNG data cards using `config/design_tokens.json`, and backfilled 10 trading days (`2026-12-02` to `2026-12-15`) into `output/briefs/`.
5. **Static Website & Public-Copy Lint (`src/nabz/site/`, `src/nabz/lint.py`, `site/`)**: Token-driven stylesheet (`site/assets/style.css`) generated from `config/design_tokens.json`, 50 semantic HTML pages (Home, Pricing, Methodology, 30 Company Snapshot pages with inline-SVG price charts & pillar bars, 12 Sector pages, Brief Archive, Screener with vanilla JS + `site/data/screener.json`, About), `sitemap.xml`, `robots.txt`, `output/exports/utm_links.csv`, and automated public-copy lint.
6. **12-Month GTM KPI Model (`src/nabz/model/gtm.py`, `config/assumptions.yaml`)**: Conservative / Base / Optimistic 12-month projections, 3×3 conversion & CAC (`+-25%`) sensitivity table, and tidy Power BI CSVs in `output/exports/` (`fact_monthly.csv`, `dim_scenario.csv`, `assumptions_long.csv`, `sensitivity.csv`).
7. **Hardening & CI (`.pre-commit-config.yaml`, `.github/workflows/ci.yml`, `README.md`, `docs/limitations.md`)**: Ruff + gitleaks pre-commit config, GitHub Actions CI running `ruff check .`, `pytest -v`, and a fresh-clone end-to-end site/model/lint build.

---

## 2. Phase Acceptance Status

| Phase | Status | Reason / Evidence |
| --- | --- | --- |
| Phase 1 — Universe & Database | **pass** | Live KSE-30 universe (30 symbols, 0 `UNKNOWN` sectors) saved to `data/seed/universe.csv`; idempotent `python -m nabz init` and 5 schema tests pass. |
| Phase 2 — Ingestion & Quality | **partial** | All 30 equity EOD series (37,146 rows, `2021-12-16` to `2026-12-15`) and KSE-100 index (1,239 rows) ingested with 0 failed symbols. PSX company pages publish only annual `Sales` and `Profit after Taxation` (120 rows across 4 FYs per symbol); balance-sheet fields are absent on PSX summary pages, so those fields remain NULL and are listed in `docs/manual_financials_todo.md`. |
| Phase 3 — Scoring Engine v1.0 | **partial** | Engine, `config/scoring.yaml`, `METHODOLOGY.md`, `explain` CLI, and 9 golden/edge-case tests pass. On live DB, 8 financial-sector companies are marked `Not Scored (Financial Sector)` and 22 non-financial companies truthfully output `Insufficient Data` because only `Trend` (1 of 4 pillars) is computable until balance-sheet fields are manually populated from annual reports. |
| Phase 4 — Daily Brief & Cards | **pass** | 30-term glossary (`needs_human_review`), strict validator, template + Gemini fallback, 1080×1080 PNG renderer, and 10 backfilled trading days (`2026-12-02` through `2026-12-15`) verified by unit tests and `lint-copy`. |
| Phase 5 — Static Website | **pass** | 51 HTML pages (including `/dm-plan/` Digital Marketing & Creatives showcase with 3 GravityCut `editorial-marketing-reel` MP4 videos featuring neural VO, reactive-ducked foley SFX, word-synced captions, and Pinterest-inspired VFX), `screener.json`, vanilla JS screener, token-driven CSS, promo photography, social SVGs, `sitemap.xml`, `robots.txt`, `utm_links.csv`, `vercel.json`, and `.vercelignore` generated; 0 public-copy lint violations. |
| Phase 6 — GTM KPI Model | **pass** | 3 scenarios, 9-row sensitivity table, and 4 Power BI CSVs exported and verified against accounting identity and monotonicity tests (using placeholder assumptions). |
| Phase 7 — Hardening & Docs | **pass** | `.pre-commit-config.yaml`, `.github/workflows/ci.yml`, `README.md`, `docs/limitations.md`, and `REPORT.md` complete; `ruff check .`, `pytest -v`, and `python -m nabz lint-copy` pass cleanly. |

---

## 3. Fallbacks and Assumptions (from `DECISIONS.md`)

- **Repository & Python setup**: Initialized git at workspace root with `Nabz.docx` gitignored; used `setuptools.build_meta` with `pythonpath = ["src"]` for pytest and `PYTHONPATH=src` for CLI commands instead of modifying global site-packages.
- **PSX portal endpoints**: `https://dps.psx.com.pk/robots.txt` returned HTTP 404 (no disallow rules). `/indices/KSE30` supplied the 30 constituents; `/company/{SYMBOL}` supplied `.quote__sector`, `#financials` annual highlights (in **PKR thousands `'000`**), and the `window.__ps._k` session token required in `X-Req-Id` to query `/timeseries/eod/{SYMBOL}` and `/timeseries/eod/KSE100`.
- **Unprovided OHLC fields**: PSX's EOD timeseries returns `[unix_ts, close, volume, open]`; `high` and `low` are stored as `NULL` rather than estimated.
- **Financial-sector scope**: Excluded 7 Commercial Banks (`BAFL`, `BOP`, `HBL`, `MCB`, `MEBL`, `NBP`, `UBL`) and 1 Investment Holding firm (`ENGROH`, sector `INV. BANKS / INV. COS. / SECURITIES COS.`).
- **Scoring edge cases**: `total_equity <= 0` sets Leverage = `0.0` and ROE sub-score = `0.0`; `revenue <= 0` marks Profitability missing; Trend turnaround from a `<= 0` base year applies the `40.0` loss-year cap; `< 3` computable pillars yields `Insufficient Data`.
- **Placeholder visual & commercial configs**: `config/design_tokens.json` (synced from Figma Make as `SYNCED_FROM_FIGMA`; previously placeholder), `config/pricing.yaml` (`PLACEHOLDER`), `data/seed/keywords.csv` (`PLACEHOLDER`), and `config/assumptions.yaml` (`PLACEHOLDER`).
- **Disabled runtime integrations**: `WAITLIST_FORM_ACTION` and `ANALYTICS_ID` remain disabled unless configured in `.env`.

---

## 4. Data Coverage Numbers (from `docs/coverage.md`)

- **Universe symbols**: 30 KSE-30 constituents
- **Equity EOD price rows**: 37,146 (`2021-12-16` to `2026-12-15`, 1,239 rows for 27 symbols; `ENGROH` = 1,222 with 17 gaps; `LUCK` = 1,234 with 5 gaps; `SYS` = 1,237 with 2 gaps)
- **KSE-100 index rows**: 1,239 (`2021-12-16` to `2026-12-15`)
- **Annual financial rows**: 120 rows (4 latest fiscal years per symbol: `Sales` and `Profit after Taxation` in PKR `'000`; balance-sheet columns `NULL` awaiting manual entry)
- **Load quality checks**: 0 negative prices/volumes in DB, 1 duplicate key rejected during load, 2 daily moves > 40% flagged without altering raw data (`MARI` `2024-09-16` `-88.24%`, `SYS` `2022-03-31` `-47.21%`)

---

## 5. Exact Inputs the Human Must Supply

1. **Annual report balance-sheet & missing FY figures**: Fill the company-years listed in `docs/manual_financials_todo.md` into `data/seed/financials_seed.csv` (all monetary values in **PKR `'000`**, set `source` and `verified=1`), prioritizing the 22 non-financial companies first.
2. **SEO keywords**: Replace `PLACEHOLDER` entries in `data/seed/keywords.csv` after Google Keyword Planner / Trends research.
3. **Pricing tiers**: Replace `PLACEHOLDER` PKR prices and tier copy in `config/pricing.yaml` after competitor benchmarking.
4. **GTM KPI assumptions**: Replace all `PLACEHOLDER` values in `config/assumptions.yaml` (audience, channel CAC, monthly free growth, conversion rates, churn, fixed costs), then rerun `python -m nabz model` and build the Power BI dashboard on `output/exports/*.csv`.
5. **Glossary review**: Review all 30 entries in `data/seed/glossary.csv` and update `status` from `needs_human_review`.
6. **Deployment env**: Figma design tokens are now synced (`config/design_tokens.json`, `status: SYNCED_FROM_FIGMA`) and social SVG templates are exported under `output/exports/social/`. Optionally set `WAITLIST_FORM_ACTION` / `NABZ_BASE_URL` in `.env`, then re-run `python -m nabz build-site`.

---

## 6. Known Gaps

- **Non-financial snapshots currently `Insufficient Data`**: Expected until audited annual-report balance-sheet fields are added to `data/seed/financials_seed.csv`.
- **Lighthouse audit not yet run**: Requires serving `site/` in a browser/Lighthouse runner (Component 4 verification step).
- **Pre-commit hooks not installed locally**: `.pre-commit-config.yaml` is committed, and `pre-commit install` can be run locally once ready (`gitleaks` requires the gitleaks hook environment).
- **Gemini `--llm gemini` live API not called**: Tested cleanly via unit-tested fallback harness; requires a user-supplied `GEMINI_API_KEY` to invoke live.

---

## 7. Commands to Run Everything

```powershell
$env:PYTHONPATH = "src"

# 1. Initialize database & seed data
python -m nabz init

# 2. Fetch PSX EOD prices, KSE-100 index, and financial highlights + coverage reports
python -m nabz ingest

# 3. Compute snapshots and inspect a company calculation
python -m nabz score
python -m nabz explain LUCK
python -m nabz explain HBL

# 4. Generate today's brief or backfill 10 trading days (.txt, _facts.json, .png)
python -m nabz brief --backfill 10
# Optional Gemini rewording (requires GEMINI_API_KEY in .env):
# python -m nabz brief --llm gemini

# 5. Build static site, screener JSON, sitemap, and UTM links
python -m nabz build-site

# 6. Run 12-month GTM KPI model and export Power BI CSVs
python -m nabz model

# 7. Run verification checks
python -m nabz lint-copy
ruff check .
pytest -v
```
