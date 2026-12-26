"""Phase 5 tests: static website generation, synced Figma tokens, SEO, UTMs, and copy lint."""

from __future__ import annotations

import csv
import json
import re
import xml.etree.ElementTree as ET
from pathlib import Path

from bs4 import BeautifulSoup

from nabz.brief.template import DISCLAIMER
from nabz.ingest.loader import load_index, load_prices
from nabz.lint import lint_text_content, run_public_copy_lint
from nabz.site.builder import build_site


def test_build_site_generates_pages_seo_and_passes_lint(
    tmp_db: Path, tmp_path: Path
) -> None:
    load_index(
        [
            {"index_name": "KSE100", "date": "2026-12-14", "close": 170000.0},
            {"index_name": "KSE100", "date": "2026-12-15", "close": 170163.52},
        ],
        db_path=tmp_db,
    )
    load_prices(
        [
            {"symbol": "LUCK", "date": "2026-12-14", "close": 418.0, "volume": 100000},
            {"symbol": "LUCK", "date": "2026-12-15", "close": 420.0, "volume": 120000},
        ],
        db_path=tmp_db,
    )
    site_dir = tmp_path / "site"
    exports_dir = tmp_path / "exports"
    briefs_dir = tmp_path / "briefs"
    briefs_dir.mkdir(parents=True, exist_ok=True)
    (briefs_dir / "2026-12-15.txt").write_text(
        f"Nabz PSX Brief - 2026-12-15\nKSE-100: 170,163.52 (+0.10%)\n{DISCLAIMER}\n",
        encoding="utf-8",
    )

    stats = build_site(
        db_path=tmp_db,
        site_dir=site_dir,
        briefs_dir=briefs_dir,
        exports_dir=exports_dir,
    )
    assert stats["company_pages"] == 3
    assert stats["social_svgs"] == 7
    assert (site_dir / "index.html").exists()
    assert (site_dir / "pricing" / "index.html").exists()
    assert (site_dir / "methodology" / "index.html").exists()
    assert (site_dir / "companies" / "LUCK" / "index.html").exists()
    assert (site_dir / "screener" / "index.html").exists()
    assert (site_dir / "assets" / "style.css").exists()
    assert (site_dir / "assets" / "screener.js").exists()
    assert (site_dir / "assets" / "site.js").exists()
    assert (site_dir / "assets" / "favicon.png").exists()
    assert (site_dir / "assets" / "nabz-market.webp").exists()
    assert (site_dir / "dm-plan" / "index.html").exists()
    assert (site_dir / "assets" / "social" / "nabz-whatsapp-avatar.svg").exists()
    assert (site_dir / "assets" / "social" / "nabz-linkedin-banner.svg").exists()
    assert (site_dir / "assets" / "social" / "nabz-instagram-slide-5.svg").exists()
    assert (site_dir / "robots.txt").exists()

    dm_html = (site_dir / "dm-plan" / "index.html").read_text(encoding="utf-8")
    assert "18-Item Requirement Map" in dm_html
    assert "SEO Product Description" in dm_html
    assert "Promotional Video Cards" in dm_html
    assert "Target Keyword Map" in dm_html
    assert "UTM-Tracked Campaign Links" in dm_html
    assert "<video controls" in dm_html
    for vid in (
        "nabz-launch-teaser.mp4",
        "nabz-methodology-explainer.mp4",
        "nabz-campus-qr.mp4",
    ):
        assert (site_dir / "assets" / "videos" / vid).exists()

    # Check social SVG exports
    social_dir = exports_dir / "social"
    assert (social_dir / "nabz-whatsapp-avatar.svg").exists()
    assert (social_dir / "nabz-linkedin-banner.svg").exists()
    assert (social_dir / "nabz-instagram-slide-5.svg").exists()

    # Check screener JSON & home page real KSE-100 pulse (no fictional Figma companies)
    screener = json.loads((site_dir / "data" / "screener.json").read_text(encoding="utf-8"))
    assert len(screener["companies"]) == 3
    home_html = (site_dir / "index.html").read_text(encoding="utf-8")
    assert "170,163.52" in home_html
    assert "Mehran Textiles" not in home_html
    assert "Zareen Foods" not in home_html
    assert "78,445.96" not in home_html

    # Check sitemap XML
    ET.parse(site_dir / "sitemap.xml")

    # Check UTM links CSV
    utm_csv = exports_dir / "utm_links.csv"
    assert utm_csv.exists()
    with utm_csv.open("r", encoding="utf-8", newline="") as f:
        utm_rows = list(csv.DictReader(f))
    assert {r["channel"] for r in utm_rows} == {"whatsapp", "campus", "linkedin", "instagram"}

    # Check every HTML page has unique <title>, <meta description>, OG tags, <main>, and disclaimer
    titles: set[str] = set()
    for html_path in site_dir.rglob("*.html"):
        soup = BeautifulSoup(html_path.read_text(encoding="utf-8"), "html.parser")
        title = soup.find("title")
        assert title and title.text.strip()
        assert title.text.strip() not in titles, f"Duplicate title: {title.text}"
        titles.add(title.text.strip())
        assert soup.find("meta", attrs={"name": "description"}) is not None
        assert soup.find("meta", attrs={"property": "og:title"}) is not None
        assert soup.find("main") is not None
        assert DISCLAIMER in soup.get_text(" ")

    # Check CSS uses synced Figma design tokens and self-hosted WOFF2 fonts
    css_text = (site_dir / "assets" / "style.css").read_text(encoding="utf-8")
    assert "--color-paper: #F9FCFB;" in css_text
    assert "--color-pulse: #CB382F;" in css_text
    assert "--color-teal: #00664E;" in css_text
    assert "--color-marigold: #FFDB45;" in css_text
    assert "fonts.googleapis.com" not in css_text
    assert "fonts.gstatic.com" not in css_text
    font_refs = re.findall(r"url\('\./fonts/([^']+\.woff2)'\)", css_text)
    assert len(font_refs) >= 8
    for fname in font_refs:
        fpath = site_dir / "assets" / "fonts" / fname
        assert fpath.exists(), f"Missing self-hosted font: {fpath}"
        assert fpath.read_bytes()[:4] == b"wOF2", f"Invalid WOFF2 magic bytes: {fpath}"

    # Public-copy lint must pass cleanly
    violations = run_public_copy_lint(site_dir=site_dir, briefs_dir=briefs_dir)
    assert violations == []


def test_public_copy_lint_catches_forbidden_language() -> None:
    bad_html = f"<html><body><p>Buy now! {DISCLAIMER}</p></body></html>"
    v1 = lint_text_content(bad_html, "test.html")
    assert any("buy" in v.lower() for v in v1)

    no_disc = "<html><body><p>Neutral market overview.</p></body></html>"
    v2 = lint_text_content(no_disc, "test.html")
    assert any("disclaimer" in v.lower() for v in v2)


def test_markdown_renderer_blocks_unsafe_schemes() -> None:
    from nabz.site.markdown_render import render_markdown

    rendered = render_markdown(
        "[safe](https://example.com) [rel](/methodology/) "
        "[bad1](javascript:alert(1)) [bad2](data:text/html,hi)"
    )
    assert '<a href="https://example.com">safe</a>' in rendered
    assert '<a href="/methodology/">rel</a>' in rendered
    assert "javascript:" not in rendered.lower()
    assert "data:" not in rendered.lower()
    assert "bad1" in rendered and "bad2" in rendered
