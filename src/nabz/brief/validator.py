"""Strict validator for generated daily market briefs."""

from __future__ import annotations

import re
from typing import Any

from nabz.brief.template import DISCLAIMER

FORBIDDEN_RECOMMENDATION_TERMS = (
    "buy",
    "sell",
    "target price",
    "guaranteed",
    "upgrade",
    "downgrade",
    "rated",
)

FORBIDDEN_VENDORS_AGENCIES = (
    "bloomberg",
    "reuters",
    "refinitiv",
    "s&p",
    "standard & poor",
    "moody",
    "fitch",
    "pacra",
    "vis credit",
    "morningstar",
    "yahoo finance",
    "capital iq",
    "factset",
)

NON_TICKER_UPPERCASE = {
    "PSX",
    "KSE",
    "PKR",
    "CEO",
    "EPS",
    "ROE",
    "PE",
    "CAGR",
    "EBITDA",
    "GDP",
    "SBP",
    "SECP",
    "IPO",
    "ETF",
    "NAV",
    "AGM",
    "LDCP",
    "VAR",
    "YTD",
    "FY",
    "CY",
    "USD",
    "VOL",
    "AVG",
    "VS",
    "IT",
    "TV",
    "OK",
    "UK",
    "US",
    "EU",
    "AI",
    "IO",
}


def _collect_facts_numbers(obj: Any, out: set[float]) -> None:
    if isinstance(obj, bool):
        return
    if isinstance(obj, (int, float)):
        val = float(obj)
        out.add(val)
        out.add(abs(val))
    elif isinstance(obj, dict):
        for v in obj.values():
            _collect_facts_numbers(v, out)
    elif isinstance(obj, list):
        for item in obj:
            _collect_facts_numbers(item, out)


def _collect_facts_symbols(facts: dict[str, Any]) -> set[str]:
    syms: set[str] = set()
    for key in ("top_gainers", "top_losers"):
        for item in facts.get(key, []):
            if item.get("symbol"):
                syms.add(str(item["symbol"]).upper())
    unusual = facts.get("unusual_volume")
    if isinstance(unusual, dict) and unusual.get("symbol"):
        syms.add(str(unusual["symbol"]).upper())
    return syms


def _number_matches_facts(value: float, scaled_by_suffix: bool, fact_nums: set[float]) -> bool:
    candidates = [value, abs(value)]
    for c in candidates:
        for f in fact_nums:
            af = abs(f)
            if scaled_by_suffix:
                # K/M/B formatted values round to 1 or 2 decimals of scaled number
                if af > 0 and abs(c - af) / af <= 0.015:
                    return True
            else:
                for dec in (0, 1, 2):
                    if abs(c - round(af, dec)) <= 1e-6:
                        return True
    return False


def validate_brief(
    text: str, facts: dict[str, Any], max_words: int = 150
) -> tuple[bool, list[str]]:
    """Validate word count, disclaimer, forbidden copy, numbers, and tickers."""
    errors: list[str] = []
    stripped = text.strip()
    if not stripped:
        return False, ["Brief text is empty."]

    words = stripped.split()
    if len(words) > max_words:
        errors.append(f"Word count {len(words)} exceeds limit of {max_words}.")

    if DISCLAIMER not in stripped:
        errors.append(f"Missing exact disclaimer: '{DISCLAIMER}'.")

    lowered = stripped.lower()
    for term in FORBIDDEN_RECOMMENDATION_TERMS:
        if re.search(rf"\b{re.escape(term)}\b", lowered):
            errors.append(f"Forbidden recommendation term found: '{term}'.")

    for vendor in FORBIDDEN_VENDORS_AGENCIES:
        if re.search(rf"\b{re.escape(vendor)}\b", lowered):
            errors.append(f"Forbidden vendor or agency reference found: '{vendor}'.")

    # Strip known identifier tokens before numeric checks (date, KSE-100, 20d)
    num_scan = stripped
    if facts.get("date"):
        num_scan = num_scan.replace(str(facts["date"]), " ")
    if facts.get("prev_date"):
        num_scan = num_scan.replace(str(facts["prev_date"]), " ")
    num_scan = re.sub(r"\bKSE-?100\b", " ", num_scan, flags=re.IGNORECASE)
    num_scan = re.sub(r"\bKSE-?30\b", " ", num_scan, flags=re.IGNORECASE)
    num_scan = re.sub(r"\b20d\b", " ", num_scan, flags=re.IGNORECASE)

    fact_nums: set[float] = set()
    _collect_facts_numbers(facts, fact_nums)

    for match in re.finditer(r"([+-]?\d[\d,]*(?:\.\d+)?)([KMBkmb])?", num_scan):
        raw_num = match.group(1).replace(",", "")
        suffix = (match.group(2) or "").upper()
        try:
            val = float(raw_num)
        except ValueError:
            continue
        mult = {"K": 1_000.0, "M": 1_000_000.0, "B": 1_000_000_000.0}.get(suffix, 1.0)
        scaled = val * mult
        if not _number_matches_facts(scaled, bool(suffix), fact_nums):
            errors.append(f"Unverified number not traced to facts.json: '{match.group(0)}'.")

    # Ticker check: uppercase tokens of length 2..6 (excluding sectors & known acronyms)
    allowed_syms = _collect_facts_symbols(facts)
    sector_tokens: set[str] = set()
    for sec_key in ("best_sector", "worst_sector"):
        sec = facts.get(sec_key)
        if isinstance(sec, dict) and sec.get("sector"):
            sector_tokens.update(re.findall(r"[A-Z]{2,8}", str(sec["sector"]).upper()))
    term_info = facts.get("term_of_the_day") or {}
    term_text = f"{term_info.get('term', '')} {term_info.get('definition', '')}".upper()
    term_tokens = set(re.findall(r"[A-Z]{2,8}", term_text))

    allowed_words = allowed_syms | NON_TICKER_UPPERCASE | sector_tokens | term_tokens
    for tok in re.findall(r"\b[A-Z]{2,6}\b", stripped):
        if tok in allowed_words:
            continue
        errors.append(f"Unrecognized uppercase ticker not in facts.json: '{tok}'.")

    return len(errors) == 0, errors
