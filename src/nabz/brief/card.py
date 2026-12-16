"""Render a 1080x1080 PNG daily brief card driven by config/design_tokens.json."""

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
    """Render a 1080x1080 PNG summary card for a daily brief."""
    tokens = load_design_tokens(tokens_path)
    colors = tokens["colors"]

    w, h = 1080, 1080
    img = Image.new("RGB", (w, h), colors["paper"])
    draw = ImageDraw.Draw(img)

    f_serif_lg = _load_font(
        ["georgiab.ttf", "DejaVuSerif-Bold.ttf", "LiberationSerif-Bold.ttf"], 54
    )
    f_serif_md = _load_font(
        ["georgiab.ttf", "DejaVuSerif-Bold.ttf", "LiberationSerif-Bold.ttf"], 32
    )
    f_sans_md = _load_font(["arialbd.ttf", "DejaVuSans-Bold.ttf", "LiberationSans-Bold.ttf"], 26)
    f_sans_sm = _load_font(["arial.ttf", "DejaVuSans.ttf", "LiberationSans-Regular.ttf"], 22)
    f_mono_lg = _load_font(["consolab.ttf", "DejaVuSansMono-Bold.ttf"], 48)
    f_mono_md = _load_font(["consola.ttf", "DejaVuSansMono.ttf"], 24)
    f_caption = _load_font(["arial.ttf", "DejaVuSans.ttf", "LiberationSans-Regular.ttf"], 19)

    pad = 60

    # Header: wordmark + pulse line + date
    draw.text((pad, 48), "nabz", fill=colors["ink"], font=f_serif_lg)
    draw.text((pad + 150, 66), "PSX DAILY BRIEF", fill=colors["muted"], font=f_sans_sm)
    draw.text((w - pad - 180, 64), str(facts["date"]), fill=colors["ink"], font=f_mono_md)

    # Pulse motif divider
    y_div = 128
    pulse_pts = [
        (pad, y_div),
        (pad + 180, y_div),
        (pad + 205, y_div - 18),
        (pad + 225, y_div + 20),
        (pad + 245, y_div - 10),
        (pad + 265, y_div),
        (w - pad, y_div),
    ]
    draw.line(pulse_pts[:6], fill=colors["pulse"], width=4)
    draw.line(pulse_pts[5:], fill=colors["line"], width=2)

    # KSE-100 summary card
    kse = facts["kse100"]
    kse_up = float(kse["pct_change"]) >= 0
    kse_color = colors["up_text"] if kse_up else colors["down_text"]
    arrow = "^" if kse_up else "v"

    draw.rounded_rectangle(
        (pad, 160, w - pad, 310),
        radius=12,
        fill=colors["surface"],
        outline=colors["line"],
        width=2,
    )
    draw.text((pad + 28, 182), "KSE-100 INDEX CLOSE", fill=colors["muted"], font=f_sans_sm)
    draw.text((pad + 28, 222), f"{kse['close']:,.2f}", fill=colors["ink"], font=f_mono_lg)
    draw.text(
        (w - pad - 240, 228),
        f"{arrow} {kse['pct_change']:+.2f}%",
        fill=kse_color,
        font=f_mono_lg,
    )

    # Two columns: Top Gainers & Top Losers
    col_w = (w - pad * 2 - 24) // 2
    y_cols = 336
    col_h = 300

    for idx, (title, items, accent) in enumerate(
        [
            ("TOP GAINERS (KSE-30)", facts.get("top_gainers", []), colors["up_text"]),
            ("TOP LOSERS (KSE-30)", facts.get("top_losers", []), colors["down_text"]),
        ]
    ):
        x0 = pad + idx * (col_w + 24)
        draw.rounded_rectangle(
            (x0, y_cols, x0 + col_w, y_cols + col_h),
            radius=12,
            fill=colors["surface"],
            outline=colors["line"],
            width=2,
        )
        draw.text((x0 + 24, y_cols + 22), title, fill=colors["muted"], font=f_sans_sm)
        for row_i, item in enumerate(items[:3]):
            ry = y_cols + 72 + row_i * 72
            draw.text((x0 + 24, ry), str(item["symbol"]), fill=colors["ink"], font=f_sans_md)
            draw.text(
                (x0 + 24, ry + 30),
                f"Vol {format_volume(item['volume'])}",
                fill=colors["muted"],
                font=f_caption,
            )
            draw.text(
                (x0 + col_w - 140, ry + 6),
                f"{item['pct_change']:+.2f}%",
                fill=accent,
                font=f_mono_md,
            )

    # Sectors & Volume strip
    y_sec = 660
    draw.rounded_rectangle(
        (pad, y_sec, w - pad, y_sec + 110),
        radius=12,
        fill=colors["surface"],
        outline=colors["line"],
        width=2,
    )
    best = facts.get("best_sector")
    worst = facts.get("worst_sector")
    if best and worst:
        draw.text(
            (pad + 24, y_sec + 20),
            f"Best Sector: {best['sector'].title()} ({best['avg_pct_change']:+.2f}%)",
            fill=colors["up_text"],
            font=f_sans_sm,
        )
        draw.text(
            (pad + 24, y_sec + 58),
            f"Worst Sector: {worst['sector'].title()} ({worst['avg_pct_change']:+.2f}%)",
            fill=colors["down_text"],
            font=f_sans_sm,
        )

    # Term of the day
    y_term = 794
    term = facts["term_of_the_day"]
    draw.rounded_rectangle(
        (pad, y_term, w - pad, y_term + 188),
        radius=12,
        fill=colors["surface"],
        outline=colors["line"],
        width=2,
    )
    draw.text((pad + 24, y_term + 18), "TERM OF THE DAY", fill=colors["pulse_text"], font=f_sans_sm)
    draw.text((pad + 24, y_term + 48), str(term["term"]), fill=colors["ink"], font=f_serif_md)
    wrapped = textwrap.fill(str(term["definition"]), width=76)
    draw.multiline_text(
        (pad + 24, y_term + 94), wrapped, fill=colors["muted"], font=f_sans_sm, spacing=6
    )

    # Footer disclaimer
    draw.text((pad, 1015), DISCLAIMER, fill=colors["muted"], font=f_caption)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path, format="PNG")
    return out_path
