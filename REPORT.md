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
| Phase 2 — Ingestion & Quality | **pass** | All 30 equity EOD series (37,296 rows, `2021-12-16` to `2026-12-22`) and KSE-100 index (1,244 rows) ingested with 0 failed symbols. Automated Mon–Fri post-close GitHub Action (`.github/workflows/daily-update.yml`, run `51076225307`) refreshes prices and recent briefs automatically, with optional personal Gmail digest delivery when `DIGEST_EMAIL` and `SMTP_APP_PASSWORD` secrets are set. 20 non-financial companies now include verified audited balance-sheet rows in `data/seed/financials_seed.csv`; remaining missing items stay `NULL` and are tracked in `docs/manual_financials_todo.md`. |
| Phase 3 — Scoring Engine v1.0 | **pass** | Engine, `config/scoring.yaml`, `METHODOLOGY.md`, `explain` CLI, and 9 golden/edge-case tests pass. On live DB (`2026-12-22`), 20 of 22 non-financial companies are live-scored across all three bands (`Healthy`: 9, `Mixed`: 8, `Stretched`: 3), 2 truthfully show `Insufficient Data` (`HUBC`, `SNGP`), and 8 financial-sector companies are excluded as `Not Scored (Financial Sector)` with an explainer banner on `/companies/`. |
| Phase 4 — Daily Brief & Cards | **pass** | 30-term glossary (`reviewed`), strict validator, template + Gemini fallback, 1080×1080 PNG renderer, and 15 archived trading days (`2026-12-02` through `2026-12-22`) verified by unit tests, `validate_brief` (5 latest briefs: 65–77 words each), and `lint-copy`. Published on `/`, `/briefs/`, and RSS `/feed.xml`. |
| Phase 5 — Static Website | **pass** | 51 HTML pages (including live Latest Daily Brief on `/`, scored-first `/companies/`, `/dm-plan/` Digital Marketing & Creatives showcase with 3 GravityCut `editorial-marketing-reel` MP4 videos featuring neural VO, reactive-ducked foley SFX, word-synced captions, and Pinterest-inspired VFX), `feed.xml` RSS 2.0, `screener.json`, vanilla JS screener, token-driven CSS, bespoke Nabz favicons (`svg`/`png`/`ico`), Formspree AJAX waitlist, promo photography, social SVGs, `sitemap.xml`, `robots.txt`, `utm_links.csv`, `vercel.json`, and anchored `.vercelignore` deployed live at `https://mfknbs-nabz.vercel.app`; 0 public-copy lint violations; Lighthouse: Performance 87, Accessibility 100, Best Practices 100, SEO 100. |
| Phase 6 — GTM KPI Model | **pass** | 3 scenarios, 9-row sensitivity table, and 4 Power BI CSVs exported and verified against accounting identity and monotonicity tests using Pakistan-benchmarked assumptions (Base BE month 5, cumulative month 7). |
| Phase 7 — Hardening & Docs | **pass** | `.pre-commit-config.yaml`, `.github/workflows/ci.yml`, `README.md`, `docs/limitations.md`, and `REPORT.md` complete; `ruff check .`, `pytest -v`, and `python -m nabz lint-copy` pass cleanly. |

---

## 3. Fallbacks and Assumptions (from `DECISIONS.md`)

- **Repository & Python setup**: Initialized git at workspace root with `Nabz.docx` gitignored; used `setuptools.build_meta` with `pythonpath = ["src"]` for pytest and `PYTHONPATH=src` for CLI commands instead of modifying global site-packages.
- **PSX portal endpoints**: `https://dps.psx.com.pk/robots.txt` returned HTTP 404 (no disallow rules). `/indices/KSE30` supplied the 30 constituents; `/company/{SYMBOL}` supplied `.quote__sector`, `#financials` annual highlights (in **PKR thousands `'000`**), and the `window.__ps._k` session token required in `X-Req-Id` to query `/timeseries/eod/{SYMBOL}` and `/timeseries/eod/KSE100`.
- **Unprovided OHLC fields**: PSX's EOD timeseries returns `[unix_ts, close, volume, open]`; `high` and `low` are stored as `NULL` rather than estimated.
- **Financial-sector scope**: Excluded 7 Commercial Banks (`BAFL`, `BOP`, `HBL`, `MCB`, `MEBL`, `NBP`, `UBL`) and 1 Investment Holding firm (`ENGROH`, sector `INV. BANKS / INV. COS. / SECURITIES COS.`).
- **Scoring edge cases**: `total_equity <= 0` sets Leverage = `0.0` and ROE sub-score = `0.0`; `revenue <= 0` marks Profitability missing; Trend turnaround from a `<= 0` base year applies the `40.0` loss-year cap; `< 3` computable pillars yields `Insufficient Data`.
- **Benchmarked visual & commercial configs**: `config/design_tokens.json` (`SYNCED_FROM_FIGMA`), `config/pricing.yaml` (`BENCHMARKED`), `data/seed/keywords.csv` (`Researched`, intent & priority mapped), `config/dm_plan.yaml` (4 Pakistani PSX ecosystem competitors benchmarked), and `config/assumptions.yaml` (`Benchmarked`).
- **Deployment & automation**: Anchored `.vercelignore` paths so `site/data/screener.json` uploads and serves HTTP 200 on Vercel; added `.github/workflows/daily-update.yml` (Mon–Fri 12:30 UTC / 5:30 PM PKT) with an ingest completeness safety guard.
- **Waitlist & analytics runtime**: `site.js` saves waitlist submissions locally via `localStorage` when `WAITLIST_FORM_ACTION` is unset and switches cleanly to native POST when configured. `ANALYTICS_ID` remains disabled unless configured in `.env`.

---

## 4. Data Coverage Numbers (from `docs/coverage.md`)

- **Universe symbols**: 30 KSE-30 constituents
- **Equity EOD price rows**: 37,296 (`2021-12-16` to `2026-12-22`)
- **KSE-100 index rows**: 1,244 (`2021-12-16` to `2026-12-22`)
- **Annual financial rows**: 120 rows (4 latest fiscal years per symbol; 20 non-financial companies verified with audited balance-sheet figures in `data/seed/financials_seed.csv` — `verified=1`, preserved across automated daily ingestion)
- **Daily briefs archived**: 15 trading days (`2026-12-02` to `2026-12-22`)
- **Load quality checks**: 0 negative prices/volumes in DB, 2 daily moves > 40% flagged without altering raw data (`MARI` `2024-09-16` `-88.24%`, `SYS` `2022-03-31` `-47.21%`)

---

## 5. Optional External-Account & Follow-Up Items

1. **Remaining 2 non-financial balance sheets**: Add verified audited annual-report balance-sheet rows for `HUBC` and `SNGP` (plus `total_debt` sub-lines where left blank) into `data/seed/financials_seed.csv` (`verified=1`).
2. **Optional personal daily email digest**: Generate a Google App Password and add `DIGEST_EMAIL` and `SMTP_APP_PASSWORD` to GitHub repository Actions secrets so `daily-update.yml` emails you the daily brief + PNG card automatically.
3. **Power BI Desktop & future WhatsApp Channel**: Open `output/exports/*.csv` in Power BI Desktop to assemble the visual deck; WhatsApp Channel remains cleanly marked as coming soon until ready.
4. **Live Gemini brief wording**: Optionally add `GEMINI_API_KEY` to `.env` if you want `--llm gemini` stylistic rewording (template output already passes every validation rule).

---

## 6. Known Gaps

- **2 non-financial snapshots remain `Insufficient Data`**: `HUBC` and `SNGP` await verified audited balance-sheet inputs (`verified=1`), and some scored companies leave `total_debt` blank (`Missing`) where IFRS-16 lease/debt sub-lines were not individually confirmed.
- **Pre-commit hooks not installed locally**: `.pre-commit-config.yaml` is committed, and `pre-commit install` can be run locally once ready (`gitleaks` requires the gitleaks hook environment).
- **Gemini `--llm gemini` live API not called**: Tested cleanly via unit-tested fallback harness; requires a user-supplied `GEMINI_API_KEY` to invoke live.
- **Lighthouse audit completed**: Live run against `https://mfknbs-nabz.vercel.app` scored Performance `87`, Accessibility `100`, Best Practices `100`, and SEO `100`.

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
