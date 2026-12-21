"""Render a 1080x1080 PNG daily brief card driven by synced Figma design_tokens.json."""

from __future__ import annotations

import json
import textwrap
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont

from nabz.brief.template import DISCLAIMER, format_volume
from nabz.paths import CONFIG_DIR


def load_design_tokens(tokens_path: Path | None = None) -> dict[str, Any]:
    """Load design tokens from config/design_tokens.json."""
    path = tokens_path or (CONFIG_DIR / "design_tokens.json")
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def _load_font(candidates: list[str], size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    font_dirs = [
        Path("C:/Windows/Fonts"),
        Path("/usr/share/fonts/truetype/dejavu"),
        Path("/usr/share/fonts/truetype/liberation"),
    ]
    for name in candidates:
        for d in font_dirs:
            fp = d / name
            if fp.exists():
                try:
                    return ImageFont.truetype(str(fp), size=size)
                except OSError:
                    continue
    return ImageFont.load_default()


def render_brief_card(
    facts: dict[str, Any],
    out_path: Path,
    tokens_path: Path | None = None,
) -> Path:
    """Render a 1080x1080 PNG summary card matching the synced Figma brief design."""
    tokens = load_design_tokens(tokens_path)
    c = tokens["colors"]

    w, h = 1080, 1080
    img = Image.new("RGB", (w, h), c["paper"])
    draw = ImageDraw.Draw(img)

    f_serif_xl = _load_font(["georgiab.ttf", "DejaVuSerif-Bold.ttf"], 72)
    f_serif_md = _load_font(["georgiab.ttf", "DejaVuSerif-Bold.ttf"], 42)
    f_sans_bold = _load_font(["arialbd.ttf", "DejaVuSans-Bold.ttf"], 24)
    f_sans_sm = _load_font(["arial.ttf", "DejaVuSans.ttf"], 23)
    f_mono_lg = _load_font(["consolab.ttf", "DejaVuSansMono-Bold.ttf"], 52)
    f_mono_md = _load_font(["consolab.ttf", "DejaVuSansMono-Bold.ttf"], 29)
    f_mono_sm = _load_font(["consolab.ttf", "DejaVuSansMono-Bold.ttf"], 22)
    f_caption = _load_font(["arial.ttf", "DejaVuSans.ttf"], 18)

    pad = 64

    # Wordmark "nabz" with integrated pulse line underneath (Figma standard logo)
    draw.text((pad, 36), "nabz", fill=c["ink"], font=f_serif_xl)
    pulse_pts = [
        (pad + 2, 122),
        (pad + 68, 122),
        (pad + 78, 115),
        (pad + 86, 130),
        (pad + 96, 108),
        (pad + 104, 122),
        (pad + 150, 122),
    ]
    draw.line(pulse_pts, fill=c["pulse"], width=4)

    # Marigold kicker strip: DAILY BRIEF / YYYY-MM-DD
    kicker_text = f"DAILY BRIEF  /  {facts['date']}"
    draw.rounded_rectangle((pad, 158, pad + 470, 210), radius=4, fill=c["marigold"])
    draw.text((pad + 18, 172), kicker_text, fill=c["ink"], font=f_mono_sm)

    # KSE-100 headline block
    kse = facts["kse100"]
    kse_up = float(kse["pct_change"]) >= 0
    kse_move_color = c["up_text"] if kse_up else c["down_text"]
    draw.text((pad, 240), "KSE-100", fill=c["ink"], font=f_serif_xl)
    draw.text((pad, 336), f"{kse['close']:,.2f}", fill=c["teal"], font=f_mono_lg)
    draw.text((pad + 390, 336), f"{kse['pct_change']:+.2f}%", fill=kse_move_color, font=f_mono_lg)

    # Top hairline divider
    draw.line((pad, 422, w - pad, 422), fill=c["line"], width=3)

    # Two columns: Top Gainers & Top Losers
    col_x = [pad, 558]
    for idx, (heading, items, accent) in enumerate(
        [
            ("TOP GAINERS (KSE-30)", facts.get("top_gainers", []), c["up_text"]),
            ("TOP LOSERS (KSE-30)", facts.get("top_losers", []), c["down_text"]),
        ]
    ):
        x0 = col_x[idx]
        draw.text((x0, 448), heading, fill=c["muted"], font=f_sans_bold)
        for row_i, item in enumerate(items[:3]):
            ry = 492 + row_i * 58
            line_txt = f"{item['symbol']:<7} {item['pct_change']:+.2f}%"
            draw.text((x0, ry), line_txt, fill=accent, font=f_mono_md)
            draw.text(
                (x0 + 265, ry + 5),
                f"Vol {format_volume(item['volume'])}",
                fill=c["muted"],
                font=f_caption,
            )

    # Sector summary row
    best = facts.get("best_sector")
    worst = facts.get("worst_sector")
    if best and worst:
        sec_txt = (
            f"Best: {best['sector'].title()} ({best['avg_pct_change']:+.2f}%)   "
            f"|   Worst: {worst['sector'].title()} ({worst['avg_pct_change']:+.2f}%)"
        )
        draw.text((pad, 678), sec_txt, fill=c["ink"], font=f_caption)

    # Bottom hairline divider
    draw.line((pad, 718, w - pad, 718), fill=c["line"], width=3)

    # Term of the Day section
    term = facts["term_of_the_day"]
    draw.text((pad, 748), "TERM OF THE DAY", fill=c["pulse_text"], font=f_mono_sm)
    draw.text((pad, 788), str(term["term"]), fill=c["ink"], font=f_serif_md)
    wrapped = textwrap.fill(str(term["definition"]), width=72)
    draw.multiline_text((pad, 854), wrapped, fill=c["muted"], font=f_sans_sm, spacing=8)

    # Subtle bottom teal band + disclaimer strip
    draw.rectangle((0, 998, w, h), fill=c["sand"])
    draw.line((0, 998, w, 998), fill=c["line"], width=2)
    draw.text((pad, 1028), DISCLAIMER, fill=c["muted"], font=f_caption)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path, format="PNG")
    return out_path
