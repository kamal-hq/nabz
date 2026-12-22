# Nabz — Pakistan PSX Market Intelligence (MVP)

**Educational information only. Not investment advice. Not a credit rating.**

Nabz (Urdu for *pulse*) is an open, reproducible market-intelligence toolkit built for Pakistani business and finance students and early-career analysts. It combines a polite PSX data engine, a transparent 0–100 financial-health snapshot score, a strictly validated daily WhatsApp brief generator, a static token-driven website, and a 12-month GTM KPI model.

---

## Architecture

```mermaid
flowchart TD
    PSX["PSX Public Portal (dps.psx.com.pk)"] -->|"Polite <=1 req/s + disk cache"| Ingest["Ingest & Quality Checks"]
    Seeds["Tracked Seeds (universe.csv, financials_seed.csv, glossary.csv)"] --> Ingest
    Ingest --> DB[("SQLite (data/nabz.db)")]
    DB --> Score["Scoring Engine v1.0 (config/scoring.yaml)"]
    DB --> Brief["Daily Brief & 1080x1080 Card (validator + optional Gemini)"]
    Score --> Site["Static Site Builder (Jinja2 + design_tokens.json)"]
    Brief --> Site
    Assumptions["GTM Assumptions (config/assumptions.yaml)"] --> Model["12-Month KPI Model"]
    Model --> Exports["Power BI CSVs (output/exports/)"]
```

---

## Run It in 5 Commands

From a clean clone on Windows PowerShell (or Linux/macOS with `export PYTHONPATH=src`):

```powershell
$env:PYTHONPATH = "src"
python -m nabz init
python -m nabz ingest
python -m nabz score
python -m nabz brief --backfill 10
python -m nabz build-site
```

Additional commands:

```powershell
python -m nabz explain LUCK
python -m nabz model
python -m nabz lint-copy
pytest -v
ruff check .
```

---

## Deploy to Vercel (Static)

- **Live URL**: https://mfknbs-nabz.vercel.app

The repository includes [vercel.json](vercel.json) (`"framework": null`, `"outputDirectory": "site"`, `"cleanUrls": true`, `"trailingSlash": true`) and [.vercelignore](.vercelignore) (excludes `pyproject.toml` and Python sources so Vercel serves `site/` directly without invoking the Python serverless runtime).

1. Push this repository to GitHub (the pre-built `site/` folder is committed).
2. Import the GitHub repository in Vercel — no build command or Node framework is required.
3. Every route (`/`, `/briefs/`, `/companies/LUCK/`, `/screener/`, `/methodology/`, `/pricing/`, `/dm-plan/`) deploys over HTTPS automatically.

---

## Documentation & Methodology

- **Scoring rules & worked example**: [METHODOLOGY.md](METHODOLOGY.md)
- **Data coverage & quality flags**: [docs/coverage.md](docs/coverage.md)
- **Pending annual-report entries**: [docs/manual_financials_todo.md](docs/manual_financials_todo.md)
- **Known limitations**: [docs/limitations.md](docs/limitations.md)
- **Architecture & fallback log**: [DECISIONS.md](DECISIONS.md)
- **Final delivery report**: [REPORT.md](REPORT.md)

---

## Data Sources & Licensing Notes

- **Market & company highlights**: Retrieved politely from Pakistan Stock Exchange public portal endpoints (`https://dps.psx.com.pk/`) at `<= 1 req/s` with local caching (`data/raw/`, gitignored) and descriptive `User-Agent`. Public PSX data remains the property of Pakistan Stock Exchange Limited; raw portal dumps are not redistributed in this repository.
- **Seed files**: `data/seed/universe.csv`, `data/seed/financials_seed.csv`, `data/seed/glossary.csv`, and `data/seed/keywords.csv` are tracked in Git. Any verified annual-report figures entered by a human must cite the company's published annual report.
- **Public-copy guarantee**: CI enforces `python -m nabz lint-copy` to reject recommendation language (`buy`, `sell`, `target price`, `guaranteed`, `upgrade`, `downgrade`, `rated`) and ensure the educational disclaimer appears on every generated page and brief.

---

## Results

- **Live deployment & automation**: Deployed at https://mfknbs-nabz.vercel.app (with `.vercelignore` anchored so `/data/screener.json` and `/screener/` serve HTTP 200, live Latest Daily Brief on `/`, scored-first `/companies/` ordering, and RSS 2.0 feed at `/feed.xml`). Automated daily PSX EOD refresh runs Mon–Fri at 12:30 UTC (5:30 PM PKT) via [.github/workflows/daily-update.yml](.github/workflows/daily-update.yml) (verified live run `51076225307`, data through `2026-12-22`, `37,296` equity EOD rows, `1,244` KSE-100 rows), with an optional personal Gmail digest step when `DIGEST_EMAIL` and `SMTP_APP_PASSWORD` secrets are configured.
- **KSE-30 scoring coverage (20/22 non-financial live-scored)**:
  - **Healthy (9)**: `MARI` (100.00), `LUCK` (98.26), `SAZEW` (92.34), `SYS` (90.81), `FATIMA` (87.90), `OGDC` (85.12), `POL` (83.89), `PPL` (81.31), `FFC` (78.02)
  - **Mixed (8)**: `PAEL` (73.85), `MLCF` (69.64), `DGKC` (68.28), `FCCL` (65.78), `SEARL` (64.72), `EFERT` (55.92), `ATRL` (54.04), `PSO` (53.71)
  - **Stretched (3)**: `NRL` (36.42), `PTC` (5.88), `KEL` (2.93)
  - **Insufficient Data (2)**: `HUBC`, `SNGP` (awaiting full audited balance-sheet sub-lines)
  - **Not Scored — Financial Sector (8)**: `BAFL`, `BOP`, `ENGROH`, `HBL`, `MCB`, `MEBL`, `NBP`, `UBL`
- **Audited score verifications (`python -m nabz explain SYMBOL`)**:
  - `LUCK` (FY2026, Healthy): Leverage 100.00 · Liquidity 100.00 · Profitability 93.05 · Trend 100.00 → **98.26**
  - `PPL` (FY2026, Healthy): Leverage 100.00 · Liquidity 100.00 · Profitability 74.55 · Trend 50.68 → **81.31**
  - `EFERT` (FY2025, Mixed): Leverage 29.22 · Liquidity 13.70 · Profitability 80.75 · Trend 100.00 → **55.92**
  - `NRL` (FY2026, Stretched): Leverage 65.87 · Liquidity 14.46 · Profitability 25.34 · Trend 40.00 (loss-year cap) → **36.42**
  - `ATRL` (FY2026, Mixed): Leverage 100.00 · Liquidity Missing · Profitability 41.75 · Trend 20.37 → **54.04**
- **Digital Marketing Playbook (`/dm-plan/`)**: Full presentation-ready page answering all 18 course requirements plus SWOT, Pakistan market stats (PTA/HEC/DataReportal), Target Audience Persona, 7Ps Marketing Mix, SEO proof & long-tail clusters, AARRR Funnel, Month-1 PKR 48,650 Launch Budget, editorial photography, 3 GravityCut MP4 videos, and an 8-item Professor Viva Q&A Cheat Sheet.
- **5 audited daily briefs (`2026-12-16` to `2026-12-22`)**: 77, 74, 65, 72, and 75 words (all `<= 150`), exact educational disclaimer present, `validate_brief` passed 5/5, `lint-copy` 0 violations.
- **Live Lighthouse audit (`https://mfknbs-nabz.vercel.app`)**: Performance **87** · Accessibility **100** · Best Practices **100** · SEO **100**.
- **Benchmarked GTM KPI model (`output/exports/*.csv`)**: Base break-even month **5** (cumulative month **7**), 12-month Base subs **5,056.01**, revenue **PKR 392,103.99**, LTV/CAC **51.54×** (Conservative BE month 9; Optimistic BE month 3, cumulative month 5).
- **Verification suite**: `pytest` **26/26 passed**, `ruff check .` **0 errors**, `python -m nabz lint-copy` **0 violations**, glossary **30/30 reviewed**.

---

*Educational information only. Not investment advice. Not a credit rating.*
