"""Pure inline-SVG price history chart matching synced Figma aesthetics."""

from __future__ import annotations

import html


def render_price_sparkline_svg(
    symbol: str,
    points: list[tuple[str, float]],
    stroke_color: str = "#00664E",
    fill_color: str = "#E5F8EF",
    line_color: str = "#D1E0DB",
    muted_color: str = "#455952",
    width: int = 560,
    height: int = 216,
) -> str:
    """Render an accessible inline SVG line chart from (date, close) pairs."""
    if len(points) < 2:
        return (
            '<div class="chart-empty">Insufficient EOD price history to draw a chart.</div>'
        )

    closes = [float(p[1]) for p in points]
    min_c = min(closes)
    max_c = max(closes)
    pad_val = (max_c - min_c) * 0.08 if max_c > min_c else max(1.0, max_c * 0.05)
    lo = max(0.0, min_c - pad_val)
    hi = max_c + pad_val
    span = (hi - lo) if hi > lo else 1.0

    pad_left = 60.0
    pad_right = 18.0
    pad_top = 18.0
    pad_bottom = 32.0
    inner_w = width - pad_left - pad_right
    inner_h = height - pad_top - pad_bottom

    grid_parts: list[str] = []
    for step in range(5):
        frac = step / 4.0
        y = pad_top + frac * inner_h
        val = hi - frac * span
        grid_parts.append(
            f'<line x1="{pad_left:.1f}" y1="{y:.1f}" x2="{width - pad_right:.1f}" '
            f'y2="{y:.1f}" stroke="{line_color}" stroke-width="1" />'
            f'<text x="0" y="{y + 4:.1f}" fill="{muted_color}" font-size="11" '
            f'font-family="IBM Plex Mono, monospace">{val:,.1f}</text>'
        )

    coords: list[tuple[float, float]] = []
    n = len(points)
    for idx, (_, close) in enumerate(points):
        x = pad_left + (idx / (n - 1)) * inner_w
        y = pad_top + (1.0 - (float(close) - lo) / span) * inner_h
        coords.append((x, y))

    poly_pts = " ".join(f"{x:.1f},{y:.1f}" for x, y in coords)
    base_y = pad_top + inner_h
    area_pts = (
        f"{coords[0][0]:.1f},{base_y:.1f} "
        + poly_pts
        + f" {coords[-1][0]:.1f},{base_y:.1f}"
    )

    start_d, start_c = points[0][0], points[0][1]
    mid_d = points[n // 2][0]
    end_d, end_c = points[-1][0], points[-1][1]
    title = html.escape(
        f"{symbol} closing price chart from {start_d} ({start_c:,.2f}) to {end_d} ({end_c:,.2f})"
    )

    x_labels = (
        f'<text x="{pad_left:.1f}" y="{height - 8}" fill="{muted_color}" font-size="11" '
        f'font-family="IBM Plex Mono, monospace">{html.escape(start_d)}</text>'
        f'<text x="{pad_left + inner_w / 2:.1f}" y="{height - 8}" text-anchor="middle" '
        f'fill="{muted_color}" font-size="11" '
        f'font-family="IBM Plex Mono, monospace">{html.escape(mid_d)}</text>'
        f'<text x="{width - pad_right:.1f}" y="{height - 8}" text-anchor="end" '
        f'fill="{muted_color}" font-size="11" '
        f'font-family="IBM Plex Mono, monospace">{html.escape(end_d)}</text>'
    )

    return (
        f'<svg class="sparkline-svg" viewBox="0 0 {width} {height}" '
        f'role="img" aria-label="{title}">'
        f"<title>{title}</title>"
        f"{''.join(grid_parts)}"
        f'<polygon points="{area_pts}" fill="{fill_color}" fill-opacity="0.85" />'
        f'<polyline fill="none" stroke="{stroke_color}" stroke-width="2.75" '
        f'stroke-linejoin="round" stroke-linecap="round" points="{poly_pts}" />'
        f'<circle cx="{coords[0][0]:.1f}" cy="{coords[0][1]:.1f}" r="3.5" fill="{stroke_color}" />'
        f'<circle cx="{coords[-1][0]:.1f}" cy="{coords[-1][1]:.1f}" r="4" fill="{stroke_color}" />'
        f"{x_labels}"
        "</svg>"
    )
