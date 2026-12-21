"""Export Figma-synced brand social SVG templates from config/design_tokens.json."""

from __future__ import annotations

import html
from pathlib import Path
from typing import Any

from nabz.brief.template import DISCLAIMER

CAROUSEL_SLIDES = [
    (
        "01 / THE EXPLAINER",
        "What makes a company financially healthy?",
        "Four questions to ask before you look at the score.",
    ),
    (
        "02 / LEVERAGE",
        "How heavily does it rely on debt?",
        "One number to start with: debt-to-equity ratio.",
    ),
    (
        "03 / LIQUIDITY",
        "Can it cover near-term bills comfortably?",
        "One number to start with: current ratio.",
    ),
    (
        "04 / PROFITABILITY",
        "How much profit comes from sales and equity?",
        "Inputs: net profit margin and return on equity.",
    ),
    (
        "05 / TREND",
        "Are earnings growing consistently over time?",
        "Input: three-year net profit CAGR with loss-year cap.",
    ),
]


def _wrap_lines(text: str, max_chars: int) -> list[str]:
    words = text.split()
    lines: list[str] = []
    for word in words:
        if lines and len(f"{lines[-1]} {word}") <= max_chars:
            lines[-1] = f"{lines[-1]} {word}"
        else:
            lines.append(word)
    return lines


def _pulse_svg(color: str) -> str:
    return (
        f'<path d="M0 16h68l10-10 9 23 13-29 9 16h42" fill="none" '
        f'stroke="{color}" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/>'
    )


def export_social_svgs(tokens: dict[str, Any], out_dir: Path) -> list[Path]:
    """Generate WhatsApp avatar, LinkedIn banner, and 5-slide Instagram carousel SVGs."""
    c = tokens["colors"]
    out_dir.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []

    # 1. WhatsApp Channel avatar (1080x1080, survives circular crop)
    avatar_svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="1080" '
        'viewBox="0 0 1080 1080">'
        f'<rect width="1080" height="1080" fill="{c["teal"]}"/>'
        f'<text x="540" y="555" text-anchor="middle" font-weight="bold" '
        f'font-family="Fraunces, Georgia, serif" font-size="210" fill="{c["paper"]}">nabz</text>'
        f'<g transform="translate(355 585) scale(2.4)">{_pulse_svg(c["marigold"])}</g>'
        f"</svg>\n"
    )
    avatar_path = out_dir / "nabz-whatsapp-avatar.svg"
    avatar_path.write_text(avatar_svg, encoding="utf-8")
    written.append(avatar_path)

    # 2. LinkedIn banner (1584x396)
    banner_svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="1584" height="396" viewBox="0 0 1584 396">'
        f'<rect width="1584" height="396" fill="{c["paper"]}"/>'
        f'<text x="64" y="107" font-family="Fraunces, Georgia, serif" font-weight="bold" '
        f'font-size="68" fill="{c["ink"]}">nabz</text>'
        f'<g transform="translate(66 118) scale(0.72)">{_pulse_svg(c["pulse"])}</g>'
        f'<rect x="330" y="77" width="12" height="12" fill="{c["pulse"]}"/>'
        f'<text x="354" y="90" font-family="IBM Plex Mono, monospace" font-size="24" '
        f'fill="{c["teal"]}">PAKISTAN MARKET INTELLIGENCE</text>'
        f'<text x="325" y="218" font-family="Barlow Condensed, Georgia, serif" font-weight="bold" '
        f'font-size="96" fill="{c["teal"]}">READ THE MARKET.</text>'
        f'<text x="330" y="294" font-family="Inter, sans-serif" font-size="26" '
        f'fill="{c["muted"]}">Daily PSX briefs and transparent financial-health snapshots.</text>'
        f'<text x="330" y="346" font-family="Inter, sans-serif" font-size="18" '
        f'fill="{c["muted"]}">{html.escape(DISCLAIMER)}</text>'
        f"</svg>\n"
    )
    banner_path = out_dir / "nabz-linkedin-banner.svg"
    banner_path.write_text(banner_svg, encoding="utf-8")
    written.append(banner_path)

    # 3. Instagram 5-slide explainer carousel (1080x1350)
    for idx, (kicker, title, subtitle) in enumerate(CAROUSEL_SLIDES, start=1):
        title_lines = "".join(
            f'<text x="64" y="{450 + i * 96}" font-family="Fraunces, Georgia, serif" '
            f'font-weight="bold" font-size="74" fill="{c["teal"]}">{html.escape(ln)}</text>'
            for i, ln in enumerate(_wrap_lines(title, 22))
        )
        sub_lines = "".join(
            f'<text x="64" y="{850 + i * 48}" font-family="Inter, sans-serif" '
            f'font-size="32" fill="{c["ink"]}">{html.escape(ln)}</text>'
            for i, ln in enumerate(_wrap_lines(subtitle, 44))
        )
        slide_svg = (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="1350" '
            f'viewBox="0 0 1080 1350">'
            f'<rect width="1080" height="1350" fill="{c["paper"]}"/>'
            f'<text x="64" y="107" font-family="Fraunces, Georgia, serif" font-weight="bold" '
            f'font-size="64" fill="{c["ink"]}">nabz</text>'
            f'<g transform="translate(66 118) scale(0.72)">{_pulse_svg(c["pulse"])}</g>'
            f'<rect x="64" y="232" width="460" height="56" rx="4" fill="{c["marigold"]}"/>'
            f'<text x="84" y="270" font-family="IBM Plex Mono, monospace" font-size="26" '
            f'fill="{c["ink"]}">{html.escape(kicker)}</text>'
            f"{title_lines}"
            f"{sub_lines}"
            f'<g transform="translate(64 1080)">{_pulse_svg(c["pulse"])}</g>'
            f'<text x="64" y="1260" font-family="Inter, sans-serif" font-size="19" '
            f'fill="{c["muted"]}">{html.escape(DISCLAIMER)}</text>'
            f"</svg>\n"
        )
        slide_path = out_dir / f"nabz-instagram-slide-{idx}.svg"
        slide_path.write_text(slide_svg, encoding="utf-8")
        written.append(slide_path)

    return written
