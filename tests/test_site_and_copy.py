"""Phase 5 tests: static website generation, SEO metadata, UTM CSV, and public-copy lint."""

from __future__ import annotations

import csv
import json
import xml.etree.ElementTree as ET
from pathlib import Path

from bs4 import BeautifulSoup

from nabz.brief.template import DISCLAIMER
from nabz.ingest.loader import load_prices
from nabz.lint import lint_text_content, run_public_copy_lint
from nabz.site.builder import build_site


def test_build_site_generates_pages_seo_and_passes_lint(
    tmp_db: Path, tmp_path: Path
) -> None:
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
        f"Nabz PSX Brief - 2026-12-15\nKSE-100: 170,000.00 (+0.10%)\n{DISCLAIMER}\n",
        encoding="utf-8",
    )

    stats = build_site(
        db_path=tmp_db,
        site_dir=site_dir,
        briefs_dir=briefs_dir,
        exports_dir=exports_dir,
    )
    assert stats["company_pages"] == 3
    assert (site_dir / "index.html").exists()
    assert (site_dir / "pricing" / "index.html").exists()
    assert (site_dir / "methodology" / "index.html").exists()
    assert (site_dir / "companies" / "LUCK" / "index.html").exists()
    assert (site_dir / "screener" / "index.html").exists()
    assert (site_dir / "assets" / "style.css").exists()
    assert (site_dir / "assets" / "screener.js").exists()
    assert (site_dir / "robots.txt").exists()

    # Check screener JSON
    screener = json.loads((site_dir / "data" / "screener.json").read_text(encoding="utf-8"))
    assert len(screener["companies"]) == 3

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

    # Check CSS uses variables from design_tokens.json
    css_text = (site_dir / "assets" / "style.css").read_text(encoding="utf-8")
    assert "--color-paper: #F6F3EC;" in css_text
    assert "--color-pulse: #E4572E;" in css_text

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
