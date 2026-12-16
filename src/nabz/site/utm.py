"""Generate channel-tracked UTM links into output/exports/utm_links.csv."""

from __future__ import annotations

import csv
import os
from pathlib import Path
from urllib.parse import urlencode

from nabz.paths import EXPORTS_DIR

CHANNELS = [
    {"utm_source": "whatsapp", "utm_medium": "social", "utm_campaign": "daily_brief"},
    {"utm_source": "campus", "utm_medium": "offline_qr", "utm_campaign": "campus_launch"},
    {"utm_source": "linkedin", "utm_medium": "social", "utm_campaign": "analyst_content"},
    {"utm_source": "instagram", "utm_medium": "social", "utm_campaign": "carousel_explainer"},
]

LANDING_PATHS = [
    ("home", "/"),
    ("screener", "/screener/"),
    ("methodology", "/methodology/"),
    ("briefs", "/briefs/"),
    ("pricing", "/pricing/"),
]


def generate_utm_links(
    base_url: str | None = None,
    out_csv: Path | None = None,
) -> Path:
    """Write tracked UTM links for all channels and landing pages."""
    root = (base_url or os.getenv("NABZ_BASE_URL") or "https://example.github.io/nabz").rstrip("/")
    path = out_csv or (EXPORTS_DIR / "utm_links.csv")
    path.parent.mkdir(parents=True, exist_ok=True)

    rows: list[dict[str, str]] = []
    for ch in CHANNELS:
        for page_name, rel_path in LANDING_PATHS:
            params = {
                "utm_source": ch["utm_source"],
                "utm_medium": ch["utm_medium"],
                "utm_campaign": ch["utm_campaign"],
                "utm_content": page_name,
            }
            full_url = f"{root}{rel_path}?{urlencode(params)}"
            rows.append(
                {
                    "channel": ch["utm_source"],
                    "page": page_name,
                    "utm_source": ch["utm_source"],
                    "utm_medium": ch["utm_medium"],
                    "utm_campaign": ch["utm_campaign"],
                    "utm_content": page_name,
                    "url": full_url,
                }
            )

    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=[
                "channel",
                "page",
                "utm_source",
                "utm_medium",
                "utm_campaign",
                "utm_content",
                "url",
            ],
        )
        writer.writeheader()
        writer.writerows(rows)
    return path
