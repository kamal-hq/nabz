"""Fetch and save the KSE-30 universe from PSX public portal."""

from __future__ import annotations

import csv
from pathlib import Path

from bs4 import BeautifulSoup

from nabz.ingest.http_client import PoliteClient
from nabz.paths import SEED_DATA_DIR

KSE30_URL = "https://dps.psx.com.pk/indices/KSE30"
COMPANY_URL_TMPL = "https://dps.psx.com.pk/company/{symbol}"


def fetch_kse30_universe(
    client: PoliteClient | None = None,
    output_csv: Path | None = None,
) -> list[dict[str, str]]:
    """Fetch KSE-30 constituents and their PSX sectors, writing universe.csv."""
    cli = client or PoliteClient()
    idx_res = cli.get(KSE30_URL)
    if not idx_res.ok:
        raise RuntimeError(f"Failed to fetch {KSE30_URL}: {idx_res.status_code} {idx_res.error}")

    soup = BeautifulSoup(idx_res.text(), "html.parser")
    companies: list[dict[str, str]] = []
    for tr in soup.select("table tr"):
        cols = [td.get_text(" ", strip=True) for td in tr.select("td")]
        if len(cols) >= 2:
            symbol = cols[0].strip().upper()
            name = cols[1].strip()
            if symbol and name:
                companies.append({"symbol": symbol, "name": name, "sector": ""})

    if not companies:
        raise RuntimeError("No constituent rows parsed from KSE30 page")

    for row in companies:
        comp_res = cli.get(COMPANY_URL_TMPL.format(symbol=row["symbol"]))
        if comp_res.ok:
            csoup = BeautifulSoup(comp_res.text(), "html.parser")
            sec_el = csoup.select_one(".quote__sector")
            sector = sec_el.get_text(" ", strip=True) if sec_el else ""
            row["sector"] = sector or "UNKNOWN"
        else:
            row["sector"] = "UNKNOWN"

    out_path = output_csv or (SEED_DATA_DIR / "universe.csv")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["symbol", "name", "sector"])
        writer.writeheader()
        writer.writerows(companies)
    return companies
