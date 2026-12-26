"""Static website generator driven by synced Figma design_tokens.json and SQLite."""

from __future__ import annotations

import csv
import json
import os
import re
import shutil
from pathlib import Path
from typing import Any
from xml.sax.saxutils import escape as xml_escape

import yaml
from jinja2 import Environment, FileSystemLoader, select_autoescape

from nabz.brief.template import DISCLAIMER
from nabz.db.schema import get_connection
from nabz.paths import (
    BRIEFS_DIR,
    CONFIG_DIR,
    DB_PATH,
    EXPORTS_DIR,
    PROJECT_ROOT,
    SEED_DATA_DIR,
    SITE_DIR,
)
from nabz.scoring.engine import get_latest_as_of, load_scoring_config, score_company
from nabz.site.charts import render_price_sparkline_svg
from nabz.site.markdown_render import render_markdown
from nabz.site.social import export_social_svgs
from nabz.site.utm import generate_utm_links

TEMPLATES_DIR = Path(__file__).resolve().parent / "templates"
STATIC_DIR = Path(__file__).resolve().parent / "static"


def _slugify(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return slug or "other"


def _badge_meta(band: str) -> tuple[str, str]:
    if band == "Healthy":
        return "badge-healthy", "✓"
    if band == "Mixed":
        return "badge-mixed", "◐"
    if band == "Stretched":
        return "badge-stretched", "!"
    if band == "Insufficient Data":
        return "badge-muted", "○"
    return "badge-muted", "—"


def _load_keywords(keywords_csv: Path | None = None) -> dict[str, str]:
    path = keywords_csv or (SEED_DATA_DIR / "keywords.csv")
    if not path.exists():
        return {}
    out: dict[str, str] = {}
    with path.open("r", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            key = (row.get("page_key") or "").strip()
            kw = ", ".join(
                p.strip()
                for p in (row.get("target_keyword", ""), row.get("secondary_keywords", ""))
                if p and p.strip()
            )
            if key and kw:
                out[key] = kw.replace(";", ", ")
    return out


def _load_csv_rows(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8", newline="") as f:
        return [dict(r) for r in csv.DictReader(f)]


def _write_html(path: Path, html_text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(html_text, encoding="utf-8")


def build_site(
    db_path: Path = DB_PATH,
    site_dir: Path = SITE_DIR,
    briefs_dir: Path = BRIEFS_DIR,
    exports_dir: Path = EXPORTS_DIR,
    config_dir: Path = CONFIG_DIR,
    methodology_path: Path | None = None,
    keywords_csv: Path | None = None,
) -> dict[str, int]:
    """Generate the complete static website, JSON screener, sitemap, social SVGs, and UTMs."""
    tokens = json.loads((config_dir / "design_tokens.json").read_text(encoding="utf-8"))
    pricing = yaml.safe_load((config_dir / "pricing.yaml").read_text(encoding="utf-8"))
    scoring_cfg = load_scoring_config(config_dir / "scoring.yaml")
    keywords = _load_keywords(keywords_csv)
    meth_md = (methodology_path or (PROJECT_ROOT / "METHODOLOGY.md")).read_text(encoding="utf-8")
    methodology_html = render_markdown(meth_md)

    base_url = (os.getenv("NABZ_BASE_URL") or "https://mfknbs-nabz.vercel.app").rstrip("/")
    waitlist_action = (
        os.getenv("WAITLIST_FORM_ACTION") or "https://formspree.io/f/mpprozyr"
    ).strip()
    analytics_id = os.getenv("ANALYTICS_ID", "").strip()

    env = Environment(
        loader=FileSystemLoader(str(TEMPLATES_DIR)),
        autoescape=select_autoescape(["html", "xml"]),
    )

    if site_dir.exists():
        shutil.rmtree(site_dir)
    (site_dir / "assets").mkdir(parents=True, exist_ok=True)
    (site_dir / "data").mkdir(parents=True, exist_ok=True)

    # 1. Token-driven stylesheet, vanilla JS, and copied Figma static assets
    css_text = env.get_template("style.css.j2").render(**tokens)
    (site_dir / "assets" / "style.css").write_text(css_text, encoding="utf-8")
    shutil.copy2(TEMPLATES_DIR / "screener.js", site_dir / "assets" / "screener.js")
    shutil.copy2(TEMPLATES_DIR / "site.js", site_dir / "assets" / "site.js")
    for asset_name in ("favicon.svg", "favicon.png", "nabz-market.webp"):
        src_asset = STATIC_DIR / asset_name
        if src_asset.exists():
            shutil.copy2(src_asset, site_dir / "assets" / asset_name)
    ico_src = STATIC_DIR / "favicon.ico"
    if ico_src.exists():
        shutil.copy2(ico_src, site_dir / "favicon.ico")

    # Copy editorial promo photography and optional MP4 video renders
    promo_src = STATIC_DIR / "promo"
    if promo_src.exists():
        promo_dst = site_dir / "assets" / "promo"
        promo_dst.mkdir(parents=True, exist_ok=True)
        for item in sorted(promo_src.iterdir()):
            if item.is_file():
                shutil.copy2(item, promo_dst / item.name)

    videos_src = STATIC_DIR / "videos"
    if videos_src.exists():
        videos_dst = site_dir / "assets" / "videos"
        videos_dst.mkdir(parents=True, exist_ok=True)
        for item in sorted(videos_src.iterdir()):
            if item.is_file():
                shutil.copy2(item, videos_dst / item.name)

    fonts_src = STATIC_DIR / "fonts"
    if fonts_src.exists():
        fonts_dst = site_dir / "assets" / "fonts"
        fonts_dst.mkdir(parents=True, exist_ok=True)
        for item in sorted(fonts_src.iterdir()):
            if item.is_file() and (
                item.suffix.lower() in {".woff2", ".woff"} or item.name == "OFL-LICENSE.txt"
            ):
                shutil.copy2(item, fonts_dst / item.name)

    # 2. Load DB data
    as_of = get_latest_as_of(db_path)
    with get_connection(db_path) as conn:
        companies = [
            dict(r)
            for r in conn.execute(
                "SELECT symbol, name, sector FROM dim_company ORDER BY symbol"
            ).fetchall()
        ]
        all_fins = [
            dict(r)
            for r in conn.execute(
                "SELECT * FROM fact_financials_annual ORDER BY symbol, fiscal_year DESC"
            ).fetchall()
        ]
        all_prices = [
            dict(r)
            for r in conn.execute(
                "SELECT symbol, date, close FROM fact_price_daily ORDER BY symbol, date"
            ).fetchall()
        ]
        idx_rows = [
            dict(r)
            for r in conn.execute(
                """
                SELECT date, close FROM fact_index_daily
                WHERE index_name = 'KSE100'
                ORDER BY date DESC LIMIT 2
                """
            ).fetchall()
        ]

    kse_close: float | None = None
    kse_pct: float | None = None
    pulse_date = as_of
    if idx_rows:
        kse_close = float(idx_rows[0]["close"])
        pulse_date = str(idx_rows[0]["date"])
        if len(idx_rows) >= 2 and float(idx_rows[1]["close"]) > 0:
            prev_c = float(idx_rows[1]["close"])
            kse_pct = round(((kse_close - prev_c) / prev_c) * 100.0, 2)

    market_pulse = {
        "as_of": pulse_date,
        "kse100_close": kse_close,
        "kse100_pct_change": kse_pct,
        "universe_count": len(companies),
    }

    fins_by_sym: dict[str, list[dict[str, Any]]] = {}
    for fr in all_fins:
        fins_by_sym.setdefault(str(fr["symbol"]), []).append(fr)

    prices_by_sym: dict[str, list[tuple[str, float]]] = {}
    for pr in all_prices:
        prices_by_sym.setdefault(str(pr["symbol"]), []).append(
            (str(pr["date"]), float(pr["close"]))
        )

    company_cards: list[dict[str, Any]] = []
    sectors_map: dict[str, dict[str, Any]] = {}
    screener_rows: list[dict[str, Any]] = []
    sitemap_urls: list[str] = []

    base_ctx = {
        "disclaimer": DISCLAIMER,
        "analytics_id": analytics_id,
        "waitlist_form_action": waitlist_action,
        "pricing": pricing,
    }

    # 3. Render company detail pages
    comp_tmpl = env.get_template("company_detail.html")
    colors = tokens["colors"]
    for comp in companies:
        sym = str(comp["symbol"])
        sector = str(comp["sector"])
        sec_slug = _slugify(sector)
        sym_fins = fins_by_sym.get(sym, [])
        snap = score_company(
            symbol=sym,
            name=str(comp["name"]),
            sector=sector,
            fin_rows=sym_fins,
            as_of=as_of,
            config=scoring_cfg,
        )
        badge_cls, badge_icon = _badge_meta(snap.band)
        pts = prices_by_sym.get(sym, [])[-120:]
        latest_date, latest_close = (pts[-1] if pts else (None, None))
        chart_svg = render_price_sparkline_svg(
            sym,
            pts,
            stroke_color=colors["teal"],
            fill_color=colors["mist"],
            line_color=colors["line"],
            muted_color=colors["muted"],
        )

        card_summary = {
            "symbol": sym,
            "name": snap.company_name,
            "sector": sector,
            "sector_slug": sec_slug,
            "as_of": snap.as_of,
            "band": snap.band,
            "badge_class": badge_cls,
            "badge_icon": badge_icon,
            "total_score": snap.total_score,
            "trend_score": snap.pillars["trend"].score,
            "latest_close": latest_close,
            "pillars": [
                {"name": snap.pillars[k].name, "score": snap.pillars[k].score}
                for k in ("leverage", "liquidity", "profitability", "trend")
            ],
        }
        company_cards.append(card_summary)
        screener_rows.append(
            {
                "symbol": sym,
                "name": snap.company_name,
                "sector": sector,
                "latest_close": latest_close,
                "trend_score": snap.pillars["trend"].score,
                "total_score": snap.total_score,
                "band": snap.band,
                "badge_class": badge_cls,
                "badge_icon": badge_icon,
            }
        )

        sec_entry = sectors_map.setdefault(
            sec_slug, {"slug": sec_slug, "name": sector, "companies": []}
        )
        sec_entry["companies"].append(card_summary)

        html_out = comp_tmpl.render(
            **base_ctx,
            root_prefix="../../",
            nav_active="companies",
            page_title=f"{sym} ({snap.company_name}) Snapshot — Nabz",
            meta_description=(
                f"Educational financial-health snapshot for {sym} ({snap.company_name}) "
                f"in {sector} on PSX."
            ),
            meta_keywords=keywords.get("companies", ""),
            snap=snap,
            sector_slug=sec_slug,
            badge_class=badge_cls,
            badge_icon=badge_icon,
            latest_close=latest_close,
            latest_price_date=latest_date,
            price_chart_svg=chart_svg,
            fin_rows=sym_fins,
        )
        _write_html(site_dir / "companies" / sym / "index.html", html_out)
        sitemap_urls.append(f"{base_url}/companies/{sym}/")

    # 4. Write screener.json & screener/index.html
    (site_dir / "data" / "screener.json").write_text(
        json.dumps({"as_of": as_of, "companies": screener_rows}, indent=2),
        encoding="utf-8",
    )
    _write_html(
        site_dir / "screener" / "index.html",
        env.get_template("screener.html").render(
            **base_ctx,
            root_prefix="../",
            nav_active="screener",
            page_title="KSE-30 Screener — Nabz",
            meta_description="Filter and sort KSE-30 financial-health snapshots client-side.",
            meta_keywords=keywords.get("screener", ""),
        ),
    )
    sitemap_urls.append(f"{base_url}/screener/")

    # 5. Companies index (scored first, then Insufficient Data, then Financial Sector) & Sectors
    def _company_sort_key(c: dict[str, Any]) -> tuple[int, float, str]:
        if c["total_score"] is not None:
            return (0, -float(c["total_score"]), str(c["symbol"]))
        if c["band"] == "Insufficient Data":
            return (1, 0.0, str(c["symbol"]))
        return (2, 0.0, str(c["symbol"]))

    ordered_companies = sorted(company_cards, key=_company_sort_key)
    _write_html(
        site_dir / "companies" / "index.html",
        env.get_template("companies.html").render(
            **base_ctx,
            root_prefix="../",
            nav_active="companies",
            page_title="KSE-30 Companies — Nabz",
            meta_description="Directory of KSE-30 listed companies tracked by Nabz.",
            meta_keywords=keywords.get("companies", ""),
            companies=ordered_companies,
        ),
    )
    sitemap_urls.append(f"{base_url}/companies/")

    sectors_list = sorted(
        [
            {
                "slug": v["slug"],
                "name": v["name"],
                "count": len(v["companies"]),
                "companies": v["companies"],
            }
            for v in sectors_map.values()
        ],
        key=lambda x: x["name"],
    )
    _write_html(
        site_dir / "sectors" / "index.html",
        env.get_template("sectors.html").render(
            **base_ctx,
            root_prefix="../",
            nav_active="sectors",
            page_title="PSX Sectors (KSE-30) — Nabz",
            meta_description="PSX sectors represented across the KSE-30 universe.",
            meta_keywords=keywords.get("sectors", ""),
            sectors=sectors_list,
        ),
    )
    sitemap_urls.append(f"{base_url}/sectors/")

    sec_detail_tmpl = env.get_template("sector_detail.html")
    for sec in sectors_list:
        _write_html(
            site_dir / "sectors" / sec["slug"] / "index.html",
            sec_detail_tmpl.render(
                **base_ctx,
                root_prefix="../../",
                nav_active="sectors",
                page_title=f"{sec['name']} Sector — Nabz",
                meta_description=f"KSE-30 constituents in the {sec['name']} sector on PSX.",
                meta_keywords=keywords.get("sectors", ""),
                sector=sec,
            ),
        )
        sitemap_urls.append(f"{base_url}/sectors/{sec['slug']}/")

    # 6. Briefs archive
    brief_items: list[dict[str, str | None]] = []
    if briefs_dir.exists():
        (site_dir / "assets" / "briefs").mkdir(parents=True, exist_ok=True)
        for txt_file in sorted(briefs_dir.glob("*.txt"), reverse=True):
            b_date = txt_file.stem
            png_src = briefs_dir / f"{b_date}.png"
            img_rel: str | None = None
            if png_src.exists():
                shutil.copy2(png_src, site_dir / "assets" / "briefs" / f"{b_date}.png")
                img_rel = f"assets/briefs/{b_date}.png"
            brief_items.append(
                {
                    "date": b_date,
                    "text": txt_file.read_text(encoding="utf-8").strip(),
                    "image_rel": img_rel,
                }
            )
    _write_html(
        site_dir / "briefs" / "index.html",
        env.get_template("briefs.html").render(
            **base_ctx,
            root_prefix="../",
            nav_active="briefs",
            page_title="Daily PSX Market Brief Archive — Nabz",
            meta_description="Archive of WhatsApp-ready PSX daily market briefs and data cards.",
            meta_keywords=keywords.get("briefs", ""),
            briefs=brief_items,
        ),
    )
    sitemap_urls.append(f"{base_url}/briefs/")

    # 7. Methodology, Pricing, About, Home
    _write_html(
        site_dir / "methodology" / "index.html",
        env.get_template("methodology.html").render(
            **base_ctx,
            root_prefix="../",
            nav_active="methodology",
            page_title="Methodology v1.0 — Nabz",
            meta_description="Plain-language guide to the Nabz 4-pillar financial-health score.",
            meta_keywords=keywords.get("methodology", ""),
            methodology_html=methodology_html,
        ),
    )
    sitemap_urls.append(f"{base_url}/methodology/")

    _write_html(
        site_dir / "pricing" / "index.html",
        env.get_template("pricing.html").render(
            **base_ctx,
            root_prefix="../",
            nav_active="pricing",
            page_title="Pricing Plans — Nabz",
            meta_description="Illustrative Free, Student, and Pro plans for Nabz.",
            meta_keywords=keywords.get("pricing", ""),
        ),
    )
    sitemap_urls.append(f"{base_url}/pricing/")

    _write_html(
        site_dir / "about" / "index.html",
        env.get_template("about.html").render(
            **base_ctx,
            root_prefix="../",
            nav_active="about",
            page_title="About & Disclaimer — Nabz",
            meta_description="About Nabz, methodology commitments, limitations, and disclaimer.",
            meta_keywords=keywords.get("about", ""),
        ),
    )
    sitemap_urls.append(f"{base_url}/about/")

    _write_html(
        site_dir / "privacy" / "index.html",
        env.get_template("privacy.html").render(
            **base_ctx,
            root_prefix="../",
            nav_active="privacy",
            page_title="Privacy Policy — Nabz",
            meta_description="Privacy policy, third-party processors, and data deletion guide.",
            meta_keywords=keywords.get("privacy", ""),
        ),
    )
    sitemap_urls.append(f"{base_url}/privacy/")

    _write_html(
        site_dir / "terms" / "index.html",
        env.get_template("terms.html").render(
            **base_ctx,
            root_prefix="../",
            nav_active="terms",
            page_title="Terms of Service — Nabz",
            meta_description="Educational terms of service, disclaimers, and data attribution.",
            meta_keywords=keywords.get("terms", ""),
        ),
    )
    sitemap_urls.append(f"{base_url}/terms/")

    featured = next((c for c in company_cards if c["symbol"] == "LUCK"), None) or (
        company_cards[0] if company_cards else None
    )
    latest_brief = brief_items[0] if brief_items else None
    _write_html(
        site_dir / "index.html",
        env.get_template("home.html").render(
            **base_ctx,
            root_prefix="",
            nav_active="home",
            page_title="Nabz — Pakistan PSX Market Intelligence",
            meta_description=(
                "Plain-language PSX market intelligence, daily post-close briefs, and transparent "
                "KSE-30 financial-health snapshots."
            ),
            meta_keywords=keywords.get("home", ""),
            featured_company=featured,
            market_pulse=market_pulse,
            latest_brief=latest_brief,
            briefs_count=len(brief_items),
        ),
    )
    sitemap_urls.insert(0, f"{base_url}/")

    # 7b. RSS 2.0 feed for daily PSX market briefs
    rss_items = "\n".join(
        (
            "    <item>\n"
            f"      <title>{xml_escape('Nabz Daily PSX Brief — ' + str(b['date']))}</title>\n"
            f"      <link>{xml_escape(base_url + '/briefs/')}</link>\n"
            f"      <guid isPermaLink=\"false\">nabz-brief-{xml_escape(str(b['date']))}</guid>\n"
            f"      <description>{xml_escape(str(b['text']))}</description>\n"
            "    </item>"
        )
        for b in brief_items[:15]
    )
    feed_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<rss version="2.0">\n'
        "  <channel>\n"
        "    <title>Nabz — Daily PSX Market Briefs</title>\n"
        f"    <link>{xml_escape(base_url + '/briefs/')}</link>\n"
        "    <description>Educational post-close Pakistan Stock Exchange (PSX) summaries. "
        "Not investment advice. Not a credit rating.</description>\n"
        "    <language>en-pk</language>\n"
        f"{rss_items}\n"
        "  </channel>\n"
        "</rss>\n"
    )
    (site_dir / "feed.xml").write_text(feed_xml, encoding="utf-8")

    # 8. UTM links CSV & Figma-synced social SVG exports (copied into site/assets/social/)
    utm_csv_path = generate_utm_links(base_url=base_url, out_csv=exports_dir / "utm_links.csv")
    social_files = export_social_svgs(tokens, exports_dir / "social")
    social_dst = site_dir / "assets" / "social"
    social_dst.mkdir(parents=True, exist_ok=True)
    for sf in social_files:
        shutil.copy2(sf, social_dst / sf.name)

    social_assets: dict[str, Any] = {
        "avatar": "assets/social/nabz-whatsapp-avatar.svg",
        "banner": "assets/social/nabz-linkedin-banner.svg",
        "slides": [
            {"index": i, "path": f"assets/social/nabz-instagram-slide-{i}.svg"}
            for i in range(1, 6)
        ],
    }

    # 9. Digital Marketing & Class Project Showcase (/dm-plan/)
    dm_plan_path = config_dir / "dm_plan.yaml"
    if dm_plan_path.exists():
        dm_plan = yaml.safe_load(dm_plan_path.read_text(encoding="utf-8"))
        kw_path = keywords_csv or (SEED_DATA_DIR / "keywords.csv")
        keyword_rows = _load_csv_rows(kw_path)
        utm_rows = _load_csv_rows(utm_csv_path)
        scenario_rows = _load_csv_rows(exports_dir / "dim_scenario.csv")
        sensitivity_rows = _load_csv_rows(exports_dir / "sensitivity.csv")
        latest_brief_png = (
            brief_items[0]["image_rel"]
            if brief_items and brief_items[0].get("image_rel")
            else None
        )
        video_cards: list[dict[str, Any]] = []
        for v in dm_plan.get("videos", []):
            vf = str(v.get("video_file") or "")
            video_rel = (
                f"assets/videos/{vf}"
                if vf and (videos_src / vf).exists()
                else None
            )
            video_cards.append({**v, "video_rel": video_rel})

        sitemap_urls.append(f"{base_url}/dm-plan/")
        _write_html(
            site_dir / "dm-plan" / "index.html",
            env.get_template("dm_plan.html").render(
                **base_ctx,
                root_prefix="../",
                nav_active="dm_plan",
                page_title="Digital Marketing Plan & Creatives — Nabz",
                meta_description=dm_plan["foundation"]["seo_meta_description"],
                meta_keywords=keywords.get("dm_plan", ""),
                dm_plan=dm_plan,
                keyword_rows=keyword_rows,
                utm_rows=utm_rows,
                scenario_rows=scenario_rows,
                sensitivity_rows=sensitivity_rows,
                social_assets=social_assets,
                latest_brief_png=latest_brief_png,
                video_cards=video_cards,
                html_pages_count=len(sitemap_urls),
            ),
        )

    # 10. sitemap.xml & robots.txt
    url_nodes = "\n".join(f"  <url><loc>{xml_escape(u)}</loc></url>" for u in sitemap_urls)
    sitemap_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f"{url_nodes}\n"
        "</urlset>\n"
    )
    (site_dir / "sitemap.xml").write_text(sitemap_xml, encoding="utf-8")
    (site_dir / "robots.txt").write_text(
        f"User-agent: *\nAllow: /\nSitemap: {base_url}/sitemap.xml\n",
        encoding="utf-8",
    )

    return {
        "html_pages": len(sitemap_urls),
        "company_pages": len(company_cards),
        "sector_pages": len(sectors_list),
        "briefs_archived": len(brief_items),
        "social_svgs": len(social_files),
    }
