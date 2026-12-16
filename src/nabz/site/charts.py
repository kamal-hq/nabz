"""Pure inline-SVG mini price sparkline generator."""

from __future__ import annotations

import html


def render_price_sparkline_svg(
    symbol: str,
    points: list[tuple[str, float]],
    stroke_color: str = "#0F6B63",
    fill_color: str = "rgba(15, 107, 99, 0.08)",
    width: int = 560,
    height: int = 160,
) -> str:
    """Render an accessible inline SVG line chart from (date, close) pairs."""
    if len(points) < 2:
        return (
            '<div class="chart-empty">Insufficient EOD price history to draw a chart.</div>'
        )

    closes = [float(p[1]) for p in points]
    min_c = min(closes)
    max_c = max(closes)
    span = (max_c - min_c) if max_c > min_c else 1.0

    pad_x = 12.0
    pad_y = 16.0
    inner_w = width - 2 * pad_x
    inner_h = height - 2 * pad_y

    coords: list[tuple[float, float]] = []
    n = len(points)
    for idx, (_, close) in enumerate(points):
        x = pad_x + (idx / (n - 1)) * inner_w
        y = pad_y + (1.0 - (float(close) - min_c) / span) * inner_h
        coords.append((x, y))

    poly_pts = " ".join(f"{x:.1f},{y:.1f}" for x, y in coords)
    area_pts = (
        f"{coords[0][0]:.1f},{height - pad_y:.1f} "
        + poly_pts
        + f" {coords[-1][0]:.1f},{height - pad_y:.1f}"
    )

    start_d, start_c = points[0][0], points[0][1]
    end_d, end_c = points[-1][0], points[-1][1]
    title = html.escape(
        f"{symbol} closing price chart from {start_d} ({start_c:,.2f}) to {end_d} ({end_c:,.2f})"
    )

    return (
        f'<svg class="sparkline-svg" viewBox="0 0 {width} {height}" '
        f'role="img" aria-label="{title}">'
        f"<title>{title}</title>"
        f'<polygon points="{area_pts}" fill="{fill_color}" />'
        f'<polyline fill="none" stroke="{stroke_color}" stroke-width="2.5" '
        f'stroke-linejoin="round" stroke-linecap="round" points="{poly_pts}" />'
        "</svg>"
    )
