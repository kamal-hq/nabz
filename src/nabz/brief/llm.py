"""Optional Gemini free-tier brief rewording with strict validation fallback."""

from __future__ import annotations

import json
import os
from typing import Any

import requests

from nabz.brief.template import DISCLAIMER, render_brief_template
from nabz.brief.validator import validate_brief

GEMINI_ENDPOINT = (
    "https://generativelanguage.googleapis.com/v1beta/models/"
    "gemini-2.0-flash:generateContent"
)


def call_gemini_reword(facts: dict[str, Any], api_key: str) -> str:
    """Call Gemini REST API to reword a neutral WhatsApp brief from facts.json."""
    prompt = (
        "Rewrite this PSX daily market brief for WhatsApp in <=135 words using short lines, "
        "no markdown tables, neutral factual tone, no investment advice, "
        "and end with the exact line:\n"
        f"{DISCLAIMER}\n"
        "Every number and every stock symbol MUST come verbatim from the JSON below:\n"
        f"{json.dumps(facts, ensure_ascii=True)}"
    )
    resp = requests.post(
        GEMINI_ENDPOINT,
        headers={"x-goog-api-key": api_key},
        json={"contents": [{"parts": [{"text": prompt}]}]},
        timeout=20,
    )
    resp.raise_for_status()
    data = resp.json()
    candidates = data.get("candidates") or []
    parts = candidates[0]["content"]["parts"]
    return str(parts[0]["text"]).strip()


def generate_brief_text(
    facts: dict[str, Any],
    llm: str = "none",
    reword_fn: Any = None,
) -> tuple[str, bool, list[str]]:
    """Return (brief_text, used_llm, fallback_reasons)."""
    template_text = render_brief_template(facts)
    if llm != "gemini":
        return template_text, False, []

    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key and reword_fn is None:
        return template_text, False, ["GEMINI_API_KEY not set; used template."]

    try:
        fn = reword_fn or call_gemini_reword
        candidate = fn(facts, api_key)
    except Exception as exc:
        return template_text, False, [f"Gemini call failed ({type(exc).__name__}); used template."]

    ok, errors = validate_brief(candidate, facts)
    if not ok:
        return template_text, False, errors
    return candidate, True, []
