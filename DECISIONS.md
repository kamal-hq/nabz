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

## Phase 3 — Scoring Engine (Methodology v1.0)
- **Financial sector exclusion**: Excluded all PSX Commercial Banks (7 constituents) and `ENGROH` (`INV. BANKS / INV. COS. / SECURITIES COS.`) using `config/scoring.yaml` sector rules (`Not Scored (Financial Sector)`).
- **Edge-case math**: When `total_equity <= 0`, Leverage = `0.0` and ROE sub-score = `0.0` (avoids dividing by negative equity). When `revenue <= 0`, Net Margin is undefined and Profitability = `None`. In Trend, if `net_profit` in the base year (`t-3`) is `<= 0` while `t` is profitable, 3-year CAGR is undefined so the loss-year cap (`40.0`) is applied; if the latest year `t <= 0`, Trend = `0.0`.
- **Honest missingness**: With only PSX `Sales` and `Profit after Taxation` available prior to human annual-report entry, only the Trend pillar (for companies with 4 consecutive years) is computable (1 of 4 pillars < 3 required), so non-financial companies truthfully output `Insufficient Data` until balance-sheet items are populated in `data/seed/financials_seed.csv`.

## Phase 4 — Daily Market Brief Generator & Data Cards
- **Design tokens & AA contrast**: `config/design_tokens.json` uses the Component 2 editorial palette (`Ink #101820`, `Paper #F6F3EC`, `Surface #FFFFFF`, `Pulse #E4572E`, `Teal #0F6B63`, `Line #E3DED3`) with AA-compliant text variants (`muted #555D6B`, `pulse_text #B83B18`, `up_text #0E6B47`, `down_text #A62626`) for small text on warm paper/white surfaces; marked `PLACEHOLDER_PRE_FIGMA_SYNC`.
- **Glossary status**: `data/seed/glossary.csv` contains 30 plain-English PSX/finance terms, all marked `needs_human_review` and checked against public-copy lint rules.
- **Unusual volume threshold**: Unusual volume requires at least 5 prior trading sessions and flags the highest-ratio universe constituent with `volume > 2.0 * trailing_20d_average`.

## Phase 5 — Static Website & Public-Copy Lint
- **Portable relative paths**: Generated HTML pages use relative `root_prefix` links (`./`, `../`, `../../`) so the static bundle works cleanly on GitHub Pages project subpaths and local previews without hard-coded domain roots.
- **Zero-dependency Markdown & charts**: Implemented a pure-Python Markdown renderer (`markdown_render.py`) for `METHODOLOGY.md` and inline SVG sparklines (`charts.py`) instead of adding client-side JS chart libraries.
- **Placeholder pricing, keywords, and disabled integrations**: `config/pricing.yaml` and `data/seed/keywords.csv` are marked `PLACEHOLDER`; `WAITLIST_FORM_ACTION` and `ANALYTICS_ID` stay disabled unless configured in `.env`.

## Phase 6 — Go-to-Market KPI Model
- **Placeholder assumptions**: All parameters in `config/assumptions.yaml` (addressable audience, channel growth, CAC, conversion rates, churn, prices, fixed costs) are explicitly marked `PLACEHOLDER` pending user market research.
- **Markov cohort LTV formula**: Blended LTV per acquired free subscriber is modeled as `(p_student * price_student / churn_student) + (p_student * p_pro * price_pro / churn_pro)`, where `p_student = conv_f2s / (conv_f2s + churn_free)` and `p_pro = conv_s2p / (conv_s2p + churn_student)`, preserving monotonic behavior across conversion and CAC sensitivities.

## Figma Design Sync
- **Source folder**: Kept `code figma/` untouched on disk and added it to `.gitignore` (matching `Nabz.docx`). Copied only static media assets (`favicon.png`, `nabz-market.webp`) into `src/nabz/site/static/`.
- **Design tokens (`SYNCED_FROM_FIGMA`)**: Replaced placeholder palette in `config/design_tokens.json` with Figma Make's exact color tokens (`Ink #11251E`, `Paper #F9FCFB`, `Surface #FFFFFF`, `Pulse #CB382F`, `Pulse Text #A82729`, `Teal #00664E`, `Up #159B68`, `Up Text #08704D`, `Down #CB382F`, `Down Text #A82729`, `Muted #455952`, `Line #D1E0DB`, `Mist #E5F8EF`, `Blush #FFF0EE`, `Sand #EEF5F4`, `Marigold #FFDB45`) and typography (`Barlow Condensed`, `Fraunces`, `Inter`, `IBM Plex Mono`).
- **Strict data grounding**: Rejected Figma Make's fictional prototype companies (`Mehran Textiles`, `Zareen Foods`, `Sahil Ceramics`) and sample index value (`78,445.96`); every rendered number and ticker comes strictly from `data/nabz.db`.
- **Social SVG templates**: Exported WhatsApp avatar (`1080×1080`), LinkedIn banner (`1584×396`), and 5-slide Instagram explainer carousel (`1080×1350`) from `config/design_tokens.json` into `output/exports/social/`.

## Vercel Deployment, Cleanup & `/dm-plan/` Showcase
- **Workspace cleanup**: Removed the already-merged `code figma/` directory; kept `Nabz.docx` untouched and gitignored.
- **Vercel config**: Added `vercel.json` with `"outputDirectory": "site"`, `"cleanUrls": true`, and `"trailingSlash": true` so relative links resolve identically on Vercel and local previews.
- **Dedicated `/dm-plan/` page**: Added `config/dm_plan.yaml` and `src/nabz/site/templates/dm_plan.html` linked in top nav, mobile nav, and footer nav covering all 18 handwritten class requirements, SEO plan + keyword map, editorial promo photography (3 bespoke PNGs), live social SVGs, 3 promo video storyboard cards (auto-switching to `<video>` when MP4s are dropped into `src/nabz/site/static/videos/`), UTM links, and GTM KPI tables.
- **GravityCut video rendering**: Rendered all 3 promotional MP4s (`nabz-launch-teaser.mp4` 1280×720 16s, `nabz-methodology-explainer.mp4` 1080×1920 18s, `nabz-campus-qr.mp4` 1080×1920 12s) via the local GravityCut engine (`render_reel.mjs` + `synth_music.py`, `--crf 21`, H.264/AAC 48 kHz) after passing `--stills` contact-sheet QA. All PSX figures match `data/nabz.db` (`2026-12-15`) and carry the mandatory educational disclaimer.
- **Vercel static-runtime fix**: Added `"framework": null`, `"installCommand": ""`, and `"buildCommand": ""` to `vercel.json` plus a root `.vercelignore` excluding `pyproject.toml` and Python sources so Vercel serves `site/` purely as static files instead of triggering `PYTHON_ENTRYPOINT_NOT_FOUND`.
- **GravityCut Marketing Skill Upgrade (`editorial-marketing-reel`)**: Analyzed the Pinterest marketing references (`references/general/pinterest-marketing-pack/`), recorded 6 reusable marketing VFX styles (`window-shadow-pill-stack`, `editorial-lens-collage`, `kinetic-word-carousel`, `tactile-sticky-cascade`, `isometric-3d-card-deck`, `toggle-switch-reveal`), added `scripts/mix_vo_foley.py` (`edge-tts` neural voiceover + `WordBoundary` kinetic captions + `O(N)` reactive-ducked 122 BPM beat + sample-accurate foley SFX), and re-rendered all 3 Nabz promotional MP4s.
