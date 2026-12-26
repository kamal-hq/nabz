# Security & Compliance Audit Report — Nabz

- **Audit date:** `2026-12-23`
- **Repository:** `kamal-hq/nabz` (static educational PSX market-intelligence MVP & Digital Marketing class project)
- **Live deployment target:** Vercel static output (`site/`) — `https://mfknbs-nabz.vercel.app`
- **Audit branch:** `security-compliance-audit` (branched from `main` at `da1d81f`; `main` untouched, nothing pushed)
- **Owner contact:** `muhammad.kamal.hq@gmail.com`

> [!NOTE]
> These compliance pages and recommendations are tailored engineering templates, not legal advice.

---

## 1. Executive Summary

**Overall Risk Rating:** **Low–Moderate** (for a public, static, zero-auth educational MVP).

No real secrets were found anywhere in the working tree or full git history, and the application has no user accounts, no cloud database, no file uploads, and no server-side API routes. The confirmed code-level hardening gaps found during recon (API key passed in URL query string, unvalidated Markdown link schemes, missing SSRF/size limits in the polite HTTP client, missing HTTP security headers, missing legal pages, and mobile horizontal overflow) have been fixed on this branch across isolated commits with tests passing.

**Top 5 Things You Must Do Now:**

1. **Merge and push `security-compliance-audit` to `main`** (after reviewing the diff below) so the security headers, Privacy Policy, Terms of Service, and mobile layout fixes go live on Vercel.
2. **Restrict Formspree Allowed Domains** in the Formspree dashboard to `mfknbs-nabz.vercel.app` (plus your custom domain if added later) to reduce cross-site spam submissions to your form endpoint.
3. **Enable Dependabot alerts and branch protection** on `kamal-hq/nabz` in GitHub Settings, and run `pip-audit` locally when convenient (`pip-audit` was not installed in this environment).
4. **Test the proposed Content-Security-Policy (CSP) in `Report-Only` mode** (`SEC-05` below) before approving enforcement, so Google Fonts, Formspree submissions, and inline styles are verified not to break.
5. **Confirm PSX data licensing before any commercial/paid launch** (`COMP-02` below) — the PSX data portal prohibits unlicensed redistribution of market data feeds; public educational coursework is low-risk, but paid subscriptions require written clearance from PSX.

---

## 2. Feature Map & Phase Status

### Tech Stack & Hosting Recon

- **Language / Runtime:** Python `>=3.12` static generator (`src/nabz/`) + vanilla HTML/CSS/JS output (`site/`)
- **Package Manager:** `setuptools` (`pyproject.toml`)
- **Hosting:** Vercel static hosting (`framework: null`, `outputDirectory: "site"` in `vercel.json`)
- **CI/CD Automation:** GitHub Actions (`.github/workflows/daily-update.yml`, Mon–Fri post-close PSX EOD refresh + optional personal Gmail SMTP digest)

### Feature Map

| Feature | Present? | Evidence |
|---|---|---|
| User login / OAuth / sessions | **No** | No auth middleware, cookies, OAuth clients, or login templates in `src/nabz/` |
| Supabase or shared database | **No** | Local gitignored SQLite build artifact (`data/nabz.db`) only; parameterized queries |
| File storage / user uploads | **No** | No upload handlers or object-storage SDKs |
| Server-side API routes / functions | **No** | Static files only (`vercel.json` serves `site/`) |
| Payments / billing | **No** | `/pricing/` displays illustrative future tiers only |
| Analytics / tracking cookies | **No** | `ANALYTICS_ID` is unset/disabled (`src/nabz/site/builder.py:106`, `src/nabz/site/templates/base.html:17-20`) |
| User-generated public content | **No** | All published content is generated from repo-controlled data & templates |
| Client-side waitlist form | **Yes** | Formspree AJAX endpoint `https://formspree.io/f/mpprozyr` (`src/nabz/site/builder.py:104`); `localStorage` fallback when unset (`src/nabz/site/templates/site.js:86`) |
| External site fetching / scraping | **Yes** | Polite PSX EOD ingestion against `https://dps.psx.com.pk` (`src/nabz/ingest/psx.py:25`, `src/nabz/ingest/http_client.py`) |
| Third-party APIs | **Yes (optional)** | Gemini REST API for optional brief rewording (`src/nabz/brief/llm.py:14-35`); optional Gmail SMTP digest in `.github/workflows/daily-update.yml` |
| External web fonts | **Yes** | Google Fonts CSS `@import` (`src/nabz/site/templates/style.css.j2:1`) |

### Personal Data Flow Summary

- **Collected:** Only what a visitor voluntarily types into the waitlist modal (name/email/optional note). No accounts, no passive analytics, no advertising cookies.
- **Stored / Processed:** Sent client-side over HTTPS to Formspree (`formspree.io`), which forwards notifications to the owner's inbox (`muhammad.kamal.hq@gmail.com`). If self-hosted with no endpoint configured, entries stay strictly in the visitor's own browser `localStorage` (`src/nabz/site/templates/site.js:86`).
- **Passive third-party disclosure:** Loading pages triggers browser requests to Vercel (static hosting logs) and Google Fonts (font CSS/files, disclosing visitor IP & user-agent to Google).
- **Owner-only automation:** Optional daily digest emails are sent exclusively to the repository owner via GitHub Actions Secrets (`GMAIL_*`); no subscriber list is stored in the repo or database.

### Phase Status

| Phase | Status | Reason |
|---|---|---|
| Phase 0 — Recon | **Ran** | Feature map and personal data flow reported before making any edits |
| Phase 1 — Secrets & Env Vars | **Ran** | Working tree + full git history scanned; zero `.env` files or real secrets found; `.env.example` sanitized |
| Phase 2 — Auth & Sessions | **Skipped** | No user login, OAuth, or session mechanism present |
| Phase 3 — Database | **Skipped** | No Supabase, cloud DB, or shared database; SQLite `data/nabz.db` is a local gitignored build artifact |
| Phase 4 — Application Security | **Ran (tailored)** | Dependency inventory, `vercel.json` headers, SSRF/size caps, Markdown link sanitization, Gemini header auth, error handling; CSP staged as `Needs approval` |
| Phase 5 — Compliance Pages | **Ran (tailored)** | Added Privacy Policy (with 30-day email deletion request path) and Terms of Service with attribution/license notes; Cookie banner & OAuth screen skipped (not applicable) |
| Phase 6 — Verify | **Ran** | Baseline & post-fix checks (`ruff`, `pytest`, `lint-copy`, 53-page rebuild, 375px single-origin mobile screenshot & overflow check) |

---

## 3. Findings Table

### Confirmed Issues & Compliance Gaps

| ID | Severity | Location (`file:line`) | Issue | Status | How to verify |
|---|---|---|---|---|---|
| `SEC-01` | Medium | `src/nabz/brief/llm.py:32,60` | Gemini API key was previously passed in the URL query string (`?key=`), risking exposure in proxy/access logs, and exception messages could echo sensitive request context. | **Fixed** (`578f21a`) | Confirm `headers={"x-goog-api-key": api_key}` in `llm.py:32` and `type(exc).__name__` logging in `llm.py:60`; run `pytest tests/test_brief_validator.py -k header`. |
| `SEC-02` | Medium | `src/nabz/site/markdown_render.py:10-31` | Markdown renderer previously accepted arbitrary link schemes (e.g., `javascript:` / `data:`) in generated anchor `href` attributes. | **Fixed** (`21f8fb0`) | Confirm `_is_safe_href()` allowlists only `http`, `https`, `mailto`, and safe relative paths; run `pytest tests/test_site_and_copy.py -k unsafe_schemes`. |
| `SEC-03` | Medium | `src/nabz/ingest/http_client.py:64-126,144,194` | `PoliteClient` had no explicit SSRF host/IP validation or response body byte cap when fetching target URLs or `robots.txt`. | **Fixed** (`fdca573`) | Confirm `_validate_url()` blocks non-HTTP(S) schemes, `localhost`/`.local`/`.internal`, and non-public IP literals, and `_read_bounded_content()` enforces 10 MB cap; run `pytest tests/test_ingest_quality.py -k ssrf`. |
| `SEC-04` | Low | `vercel.json:11-20` | Static responses lacked baseline HTTP security headers (`X-Content-Type-Options`, `Referrer-Policy`, `Permissions-Policy`, `Strict-Transport-Security`, `X-Frame-Options`). | **Fixed** (`2115266`) | After merge/deploy, inspect headers via `curl -I https://mfknbs-nabz.vercel.app/`. |
| `SEC-05` | Low | `vercel.json` | No `Content-Security-Policy` (CSP) header is configured yet. Enforcing a strict CSP blindly risks breaking Google Fonts, inline styles across templates, or Formspree submissions. | **Needs approval** | Deploy the `Content-Security-Policy-Report-Only` snippet in Section 5 first, inspect browser DevTools console for zero violations across all routes, then switch to enforcing mode. |
| `SEC-06` | Low | `.env.example:5,11` | Example environment file contained concrete project values rather than generic blank/example placeholders. | **Fixed** (`c864a70`) | Inspect `.env.example`: `WAITLIST_FORM_ACTION=` is blank and `NABZ_BASE_URL=https://your-site.vercel.app`. |
| `COMP-01` | Medium | `src/nabz/site/templates/base.html:66-67,91-92`, `src/nabz/site/templates/privacy.html`, `src/nabz/site/templates/terms.html` | Public site lacked a Privacy Policy, Terms of Service, third-party processor disclosure, and documented data deletion contact path. | **Fixed** (`eb28ed6`) | Open `/privacy/` and `/terms/` locally or on live site after deploy; verify both links appear in desktop footer and mobile nav, contact email is `muhammad.kamal.hq@gmail.com`, and effective date is `2026-12-23`. |
| `COMP-02` | Medium | `src/nabz/ingest/psx.py:25` | PSX portal footer states market data feeds may not be redistributed without permission (`marketdatarequest@psx.com.pk`). Fine for private/academic educational MVP evaluation, but represents a Terms-of-Service risk if commercialized. | **Manual action** | Keep educational disclaimer prominent on all pages; contact PSX for a data licensing inquiry before launching any paid tier or commercial redistribution. |
| `COMP-03` | Low | `src/nabz/site/templates/style.css.j2:1` | Google Fonts stylesheet is loaded from `fonts.googleapis.com`, disclosing visitor IP addresses and user-agents to Google. | **Manual action** (documented) | Disclosed honestly in `/privacy/`. Optional future improvement: self-host Barlow Condensed, Fraunces, IBM Plex Mono, and Inter under `site/assets/fonts/`. |
| `DEP-01` | Informational | `pyproject.toml:12-25` | `pip-audit` was not installed locally, so automated CVE lookup against Python dependencies could not be executed offline. Installed runtime versions checked manually: `beautifulsoup4==4.14.3`, `jinja2==3.1.6`, `matplotlib==3.10.8`, `pillow==12.1.1`, `python-dotenv==1.0.1`, `pyyaml==6.0.3`, `requests==2.34.2` (dev: `pytest==9.1.1`, `ruff==0.17.4`). | **Done** (GitHub Dependabot enabled) | Verify alerts remain active under `https://github.com/kamal-hq/nabz/security/dependabot`. (Optional later: run `pip-audit` in a clean venv if desired.) |
| `UI-01` | Medium | `src/nabz/site/templates/style.css.j2:57-64,912-936` | Wide tables, code snippets, grids, and pill navs caused horizontal overflow on small mobile screens (~375px wide). | **Fixed** (`0acc916`) | Verified via single-origin 375px iframe check (`docScrollWidth=356 <= innerWidth=371` across `/`, `/dm-plan/`, `/companies/`, `/screener/`) and visual screenshot inspection. |

### Suspected Issues (Require Owner Dashboard Verification)

| ID | Severity | Location | Issue | Status | How to verify |
|---|---|---|---|---|---|
| `COMP-04` | Low | `src/nabz/site/builder.py:104` (external Formspree dashboard) | Cannot verify from repo alone whether Formspree **Allowed Domains** restriction and spam protection (honeypot/filtering) are enabled on form `mpprozyr`. | **Done** (owner confirmed) | Formspree dashboard configured and live form submission confirmed working by owner (`2026-12-26`). |

---

## 4. Commits Made (`security-compliance-audit`)

All commits are isolated on `security-compliance-audit` (branched from `main` at `da1d81f`):

1. `c864a70` — `chore(security): keep .env.example to variable names and example values`
2. `578f21a` — `fix(security): send Gemini API key via header and sanitize error logs`
3. `21f8fb0` — `fix(security): allowlist safe URL schemes in Markdown renderer`
4. `fdca573` — `fix(security): enforce SSRF guard and response size cap in PoliteClient`
5. `2115266` — `fix(security): add non-breaking HTTP security headers to vercel.json`
6. `eb28ed6` — `feat(compliance): add Privacy Policy and Terms of Service pages linked in footer`
7. `0acc916` — `fix(ui): resolve mobile horizontal overflow and responsive breakpoints`
8. *(this report commit)* — `docs(security): add SECURITY_AUDIT.md report and verification summary`

**Verification Summary (all run cleanly without touching `main`):**

- `ruff check --no-cache .` → **All checks passed**
- `pytest -p no:cacheprovider -v` → **29/29 passed** (up from 26/26 baseline; 3 new security tests added)
- `python -B -m nabz lint-copy` → **0 violations** across all generated pages
- Mobile 375px single-origin verification → **`OK`** (`docScrollWidth=356`, `bodyScrollWidth=356`, `innerWidth=371`) on `/index.html`, `/dm-plan/index.html`, `/companies/index.html`, `/screener/index.html`, visually inspected via headless Chrome screenshot
- Static site build → **53 HTML pages** cleanly rebuilt in `site/`

---

## 5. Manual Actions for You (Click-by-Click)

1. **Formspree Allowed Domains & Spam Protection (`COMP-04`):**
   - Log in to [formspree.io](https://formspree.io) → open form **`mpprozyr`** → **Settings**.
   - Turn on **Restrict to Domains** and add `mfknbs-nabz.vercel.app` (and your custom domain if you attach one later).
   - Enable **Spam Filtering** (leave email notifications pointing to `muhammad.kamal.hq@gmail.com`).

2. **GitHub Dependabot & Branch Protection (`DEP-01`):**
   - Open `https://github.com/kamal-hq/nabz` → **Settings** → **Code security and analysis** → enable **Dependabot alerts** and **Dependabot security updates**.
   - Optional: **Settings** → **Branches** → add rule for `main` requiring pull requests and passing checks before merging.

3. **Optional CSP Rollout in Report-Only Mode (`SEC-05` — Needs Approval):**
   - Before enforcing CSP, add this header inside `vercel.json` → `headers[0].headers` on a preview branch and browse every page while watching DevTools Console:
     ```json
     {
       "key": "Content-Security-Policy-Report-Only",
       "value": "default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; font-src 'self' https://fonts.gstatic.com; script-src 'self' 'unsafe-inline'; connect-src 'self' https://formspree.io; frame-ancestors 'none'; base-uri 'self'; form-action 'self' https://formspree.io"
     }
     ```
   - Once you verify zero unexpected violations on `/`, `/companies/`, `/screener/`, `/briefs/`, `/dm-plan/`, `/privacy/`, and `/terms/` (including submitting a test waitlist entry), rename `Content-Security-Policy-Report-Only` to `Content-Security-Policy`.

4. **PSX Data Licensing Before Any Commercial Launch (`COMP-02`):**
   - For educational coursework/demo use, keep the disclaimer clearly visible (`Educational information only. Not investment advice. Not a credit rating.`).
   - If you ever launch paid subscriptions or commercial redistribution, email `marketdatarequest@psx.com.pk` first to confirm permitted redistribution terms.

5. **Run Offline/Online Dependency Scan (`DEP-01`):**
   - On an internet-connected terminal: `pip install pip-audit` then `pip-audit`.

6. **Review, Merge, and Push When Ready:**
   - Check the diff with `git log main..security-compliance-audit --oneline`.
   - When satisfied: `git checkout main; git merge security-compliance-audit; git push origin main`.

---

## 6. Shared-Database Notes

**None.** This project does **not** use Supabase or any shared database. The SQLite database (`data/nabz.db`) is a local, gitignored build artifact populated strictly by the repo's ingestion scripts using parameterized queries.

---

## 7. Items Deliberately Not Changed (and Why)

- **Enforced Content-Security-Policy (`SEC-05`):** Left out of `vercel.json` to avoid silently breaking Google Fonts (`@import`), existing inline styles/scripts, or Formspree AJAX submissions. Provided a safe `Report-Only` rollout snippet in Section 5 instead.
- **Google Fonts CDN `@import` (`COMP-03`):** Kept as-is to avoid bloating the repo with binary font files or changing typography/Lighthouse behavior mid-audit. Fully disclosed in `/privacy/`.
- **PSX EOD Ingestion Source (`COMP-02`):** Left intact because replacing PSX ingestion would alter core product behavior and live daily updates. Guarded HTTP client against SSRF/oversized responses and documented ToS risk plainly.
- **Public Waitlist Fallback in `site.js`:** Preserved `localStorage` fallback strictly for self-hosted builds without `WAITLIST_FORM_ACTION` so local demos keep working.
- **No Auth / Cookie Banner / Account Deletion Flow Added:** Per audit scope rules, skipped because the app has zero user accounts, zero tracking cookies, and zero server-side user DB.

---

## 8. Remaining Risks & 30-Day Follow-Up List

**Remaining Risks:**
- PSX data redistribution terms prohibit unlicensed commercial republication.
- Public Formspree endpoint ID (`mpprozyr`) is intentionally client-visible by design; spam exposure depends on Formspree dashboard settings.
- Absence of enforced CSP leaves defense-in-depth XSS mitigation partial until `SEC-05` completes `Report-Only` verification.
- Local offline environment lacked `gitleaks` and `pip-audit`; regex/history scan found zero secrets, but periodic automated scanning is still best practice.

**30-Day Follow-Up Checklist:**
- [x] Enable GitHub Dependabot alerts (completed by owner `2026-12-26`; local `pip-audit` optional later in a clean venv).
- [x] Complete Formspree Allowed Domains + spam protection configuration (completed & verified live by owner `2026-12-26`).
- [x] Configure and verify automated daily email digest (Gmail App Password secrets added; verified live on scheduled `2026-12-24` run with text + PNG brief card attachment delivered).
- [ ] Roll out `Content-Security-Policy-Report-Only` in Vercel preview, verify zero console reports, then promote to enforcing `Content-Security-Policy`.
- [ ] Consider self-hosting the 4 Google Fonts locally to eliminate visitor IP disclosure to Google Fonts and boost privacy/offline resilience.
- [ ] Add automated secret scanning (`gitleaks` GitHub Action) to CI workflow.
- [ ] If transitioning Nabz from a class/portfolio project to a commercial service, obtain written PSX data licensing and review privacy/terms text with a qualified lawyer.
