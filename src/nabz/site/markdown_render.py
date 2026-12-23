"""Minimal zero-dependency Markdown to semantic HTML renderer."""

from __future__ import annotations

import html
import re
from urllib.parse import urlparse


def _is_safe_href(href: str) -> bool:
    """Allow only safe link schemes and relative paths."""
    cleaned = href.strip()
    if not cleaned or any(ord(ch) < 32 for ch in cleaned):
        return False
    if cleaned.startswith(("/", "#", "./", "../")):
        return True
    parsed = urlparse(cleaned)
    if not parsed.scheme:
        prefix = re.split(r"[/?#]", cleaned, maxsplit=1)[0]
        return ":" not in prefix
    return parsed.scheme.lower() in {"http", "https", "mailto"}


def _render_inline(text: str) -> str:
    escaped = html.escape(text, quote=False)

    def _replace_link(match: re.Match[str]) -> str:
        label, raw_href = match.group(1), html.unescape(match.group(2))
        if not _is_safe_href(raw_href):
            return label
        return f'<a href="{html.escape(raw_href.strip(), quote=True)}">{label}</a>'

    escaped = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", _replace_link, escaped)
    escaped = re.sub(r"`([^`]+)`", r"<code>\1</code>", escaped)
    escaped = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", escaped)
    escaped = re.sub(r"\*([^*]+)\*", r"<em>\1</em>", escaped)
    return escaped


def _is_table_sep(line: str) -> bool:
    stripped = line.strip()
    if not (stripped.startswith("|") and stripped.endswith("|")):
        return False
    cells = [c.strip() for c in stripped.strip("|").split("|")]
    return all(bool(c) and set(c) <= {"-", ":", " "} for c in cells)


def render_markdown(md_text: str) -> str:
    """Convert Markdown subset (headings, lists, tables, block math, paragraphs) into HTML."""
    lines = md_text.splitlines()
    out: list[str] = []
    i = 0
    n = len(lines)

    while i < n:
        line = lines[i]
        stripped = line.strip()

        if not stripped:
            i += 1
            continue

        if stripped == "---":
            out.append("<hr>")
            i += 1
            continue

        # Block formula $$...$$
        if stripped.startswith("$$") and stripped.endswith("$$") and len(stripped) > 4:
            expr = html.escape(stripped[2:-2].strip())
            out.append(f'<pre class="formula-block"><code>{expr}</code></pre>')
            i += 1
            continue

        # Headings
        hm = re.match(r"^(#{1,4})\s+(.*)$", stripped)
        if hm:
            lvl = len(hm.group(1))
            out.append(f"<h{lvl}>{_render_inline(hm.group(2).strip())}</h{lvl}>")
            i += 1
            continue

        # Tables
        if (
            stripped.startswith("|")
            and i + 1 < n
            and _is_table_sep(lines[i + 1])
        ):
            headers = [c.strip() for c in stripped.strip("|").split("|")]
            out.append('<div class="table-wrap"><table><thead><tr>')
            for h_cell in headers:
                out.append(f"<th>{_render_inline(h_cell)}</th>")
            out.append("</tr></thead><tbody>")
            i += 2
            while i < n and lines[i].strip().startswith("|"):
                row_cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                out.append("<tr>")
                for cell in row_cells:
                    out.append(f"<td>{_render_inline(cell)}</td>")
                out.append("</tr>")
                i += 1
            out.append("</tbody></table></div>")
            continue

        # Unordered list
        if re.match(r"^[-*]\s+", stripped):
            out.append("<ul>")
            while i < n and re.match(r"^\s*[-*]\s+", lines[i]):
                item = re.sub(r"^\s*[-*]\s+", "", lines[i]).strip()
                out.append(f"<li>{_render_inline(item)}</li>")
                i += 1
            out.append("</ul>")
            continue

        # Ordered list
        if re.match(r"^\d+\.\s+", stripped):
            out.append("<ol>")
            while i < n and re.match(r"^\s*\d+\.\s+", lines[i]):
                item = re.sub(r"^\s*\d+\.\s+", "", lines[i]).strip()
                out.append(f"<li>{_render_inline(item)}</li>")
                i += 1
            out.append("</ol>")
            continue

        # Paragraph
        para_lines = [stripped]
        i += 1
        while (
            i < n
            and lines[i].strip()
            and not lines[i].strip().startswith(("#", "|", "---", "$$"))
            and not re.match(r"^\s*[-*]\s+", lines[i])
            and not re.match(r"^\s*\d+\.\s+", lines[i])
        ):
            para_lines.append(lines[i].strip())
            i += 1
        out.append(f"<p>{_render_inline(' '.join(para_lines))}</p>")

    return "\n".join(out)
