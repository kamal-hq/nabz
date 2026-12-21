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

- *PLACEHOLDER — Populate after manual annual-report verification, Power BI dashboard build, Lighthouse audit, and GTM research.*

---

*Educational information only. Not investment advice. Not a credit rating.*
