# Nabz — Architecture & Operational Decisions

Every key decision, data-source discovery, fallback, and assumption made during the build is logged here with a concise reason.

## Phase 1 — Repo Scaffold, Universe, and Database
- **Repository root**: Initialized git directly in `Nabz/` workspace root and gitignored `Nabz.docx` so the project stays self-contained at top level.
- **Packaging & PYTHONPATH**: Used `setuptools.build_meta` in `pyproject.toml` with `pythonpath = ["src"]` for `pytest` and `PYTHONPATH=src` for CLI runs, avoiding global `pip install` into the shared system Python environment.
- **SQLite schema & migrations**: Used plain SQL migration files (`src/nabz/db/migrations/001_init.sql`) tracked in `schema_migrations` with `PRAGMA foreign_keys = ON` and `CHECK` constraints for non-negative prices/volumes.
- **KSE-30 universe source**: Live-fetched KSE-30 constituents from `https://dps.psx.com.pk/indices/KSE30` and official PSX sector names from `.quote__sector` on `https://dps.psx.com.pk/company/{SYMBOL}`, stored in `data/seed/universe.csv` (30 constituents).

## Phase 2 — Polite PSX Ingestion & Data Quality
- **robots.txt & rate limit**: `https://dps.psx.com.pk/robots.txt` returned HTTP 404 (no disallow rules). Enforced `<=1 req/s` (`1.05s` minimum interval), disk caching under `data/raw/`, and descriptive `User-Agent: NabzResearchBot/0.1`.
- **Discovered PSX endpoints**:
  - `https://dps.psx.com.pk/company/{SYMBOL}` returns HTML with `.quote__sector`, `#financials` annual highlights (`Sales`, `Profit after Taxation`, `EPS`), and an inline `window.__ps = {"_k": "..."}` request token.
  - `https://dps.psx.com.pk/timeseries/eod/{SYMBOL}` and `https://dps.psx.com.pk/timeseries/eod/KSE100` return JSON `{"status": 1, "data": [[unix_ts, close, volume, open], ...]}` when requested with `X-Req-Id: <window.__ps._k>`, `X-Requested-With: XMLHttpRequest`, `Referer`, and session cookies.
- **OHLC handling**: The PSX EOD timeseries endpoint provides `close`, `volume`, and `open`, but not `high` or `low`; `high` and `low` are stored as `NULL` rather than estimated.
- **Financial statement units & missing fields**: PSX company pages state `"All numbers in thousands (000's) except EPS"`. All monetary columns in `fact_financials_annual` and `data/seed/financials_seed.csv` are stored in **PKR thousands (`'000`)**. Because PSX company pages only publish income-statement highlights (`Sales`, `Profit after Taxation`) and not balance-sheet fields (`total_assets`, `total_liabilities`, `total_equity`, `current_assets`, `current_liabilities`, `total_debt`), those fields are left blank/`NULL` and itemized in `docs/manual_financials_todo.md` for human entry from audited annual reports.
