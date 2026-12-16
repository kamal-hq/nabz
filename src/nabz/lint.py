"""Public-copy lint checking generated site HTML/JSON and daily briefs."""

from __future__ import annotations

import re
from pathlib import Path

from nabz.brief.template import DISCLAIMER
from nabz.brief.validator import FORBIDDEN_RECOMMENDATION_TERMS, FORBIDDEN_VENDORS_AGENCIES
from nabz.paths import BRIEFS_DIR, SITE_DIR


def lint_text_content(text: str, label: str, require_disclaimer: bool = True) -> list[str]:
    """Check a text/HTML document for forbidden copy and required disclaimer."""
    violations: list[str] = []
    # Strip HTML tags when checking visible text & attributes, but also scan raw text for JSON
    plain = re.sub(r"<script[^>]*>.*?</script>", " ", text, flags=re.DOTALL | re.IGNORECASE)
    plain = re.sub(r"<style[^>]*>.*?</style>", " ", plain, flags=re.DOTALL | re.IGNORECASE)
    plain_text = re.sub(r"<[^>]+>", " ", plain)
    lowered = plain_text.lower()

    if require_disclaimer and DISCLAIMER not in plain_text:
        violations.append(f"{label}: Missing exact disclaimer '{DISCLAIMER}'.")

    for term in FORBIDDEN_RECOMMENDATION_TERMS:
        if re.search(rf"\b{re.escape(term)}\b", lowered):
            violations.append(f"{label}: Contains forbidden recommendation word '{term}'.")

    for vendor in FORBIDDEN_VENDORS_AGENCIES:
        if re.search(rf"\b{re.escape(vendor)}\b", lowered):
            violations.append(f"{label}: Contains forbidden vendor/agency name '{vendor}'.")

    return violations


def run_public_copy_lint(
    site_dir: Path = SITE_DIR,
    briefs_dir: Path = BRIEFS_DIR,
) -> list[str]:
    """Lint all generated HTML/JSON files in site/ and .txt files in output/briefs/."""
    violations: list[str] = []

    if site_dir.exists():
        for html_file in sorted(site_dir.rglob("*.html")):
            rel = html_file.relative_to(site_dir)
            content = html_file.read_text(encoding="utf-8")
            violations.extend(lint_text_content(content, f"site/{rel}", require_disclaimer=True))

        for json_file in sorted(site_dir.rglob("*.json")):
            rel = json_file.relative_to(site_dir)
            content = json_file.read_text(encoding="utf-8")
            violations.extend(lint_text_content(content, f"site/{rel}", require_disclaimer=False))

    if briefs_dir.exists():
        for txt_file in sorted(briefs_dir.glob("*.txt")):
            rel = txt_file.name
            content = txt_file.read_text(encoding="utf-8")
            violations.extend(
                lint_text_content(content, f"output/briefs/{rel}", require_disclaimer=True)
            )

    return violations
