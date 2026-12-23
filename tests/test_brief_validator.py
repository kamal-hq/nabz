"""Phase 4 tests: brief facts, template, strict validator, LLM fallback, and PNG card."""

from __future__ import annotations

from pathlib import Path

from PIL import Image

from nabz.brief.card import render_brief_card
from nabz.brief.facts import build_daily_facts
from nabz.brief.llm import call_gemini_reword, generate_brief_text
from nabz.brief.template import DISCLAIMER, render_brief_template
from nabz.brief.validator import validate_brief
from nabz.ingest.loader import load_index, load_prices


def _seed_sample_prices(db_path: Path) -> None:
    load_index(
        [
            {"index_name": "KSE100", "date": "2026-12-14", "close": 170000.0},
            {"index_name": "KSE100", "date": "2026-12-15", "close": 170850.0},
        ],
        db_path=db_path,
    )
    load_prices(
        [
            {"symbol": "LUCK", "date": "2026-12-14", "close": 400.0, "volume": 100000},
            {"symbol": "LUCK", "date": "2026-12-15", "close": 420.0, "volume": 500000},
            {"symbol": "HBL", "date": "2026-12-14", "close": 280.0, "volume": 200000},
            {"symbol": "HBL", "date": "2026-12-15", "close": 275.0, "volume": 180000},
            {"symbol": "FFC", "date": "2026-12-14", "close": 570.0, "volume": 150000},
            {"symbol": "FFC", "date": "2026-12-15", "close": 575.7, "volume": 160000},
        ],
        db_path=db_path,
    )


def test_template_brief_passes_validator(tmp_db: Path) -> None:
    _seed_sample_prices(tmp_db)
    facts = build_daily_facts("2026-12-15", db_path=tmp_db)
    text = render_brief_template(facts)
    ok, errors = validate_brief(text, facts)
    assert ok, f"Expected template brief to pass, got errors: {errors}"
    assert len(text.split()) <= 150
    assert "|" not in text


def test_validator_rejects_bad_briefs(tmp_db: Path) -> None:
    _seed_sample_prices(tmp_db)
    facts = build_daily_facts("2026-12-15", db_path=tmp_db)
    good = render_brief_template(facts)

    # 1. Forbidden recommendation words
    for bad_word in ["buy", "sell", "target price", "guaranteed", "upgrade", "downgrade", "rated"]:
        bad_text = good.replace("Nabz PSX Brief", f"Nabz {bad_word} Brief")
        ok, _ = validate_brief(bad_text, facts)
        assert not ok, f"Validator failed to reject '{bad_word}'"

    # 2. Invented number not in facts.json
    bad_num = good.replace("170,850.00", "999,999.00")
    ok, errs = validate_brief(bad_num, facts)
    assert not ok and any("Unverified number" in e for e in errs)

    # 3. Invented ticker symbol
    bad_sym = good.replace("LUCK", "FAKECO")
    ok, errs = validate_brief(bad_sym, facts)
    assert not ok and any("Unrecognized uppercase ticker" in e for e in errs)

    # 4. Missing disclaimer
    no_disc = good.replace(DISCLAIMER, "")
    ok, errs = validate_brief(no_disc, facts)
    assert not ok and any("disclaimer" in e.lower() for e in errs)

    # 5. Exceeds 150 words
    too_long = good + " " + " ".join(["market"] * 120)
    ok, errs = validate_brief(too_long, facts)
    assert not ok and any("exceeds limit" in e for e in errs)

    # 6. Vendor/agency name
    bad_vendor = good.replace("PSX", "Bloomberg")
    ok, errs = validate_brief(bad_vendor, facts)
    assert not ok and any("vendor" in e.lower() for e in errs)


def test_llm_falls_back_to_template_on_bad_output(tmp_db: Path) -> None:
    _seed_sample_prices(tmp_db)
    facts = build_daily_facts("2026-12-15", db_path=tmp_db)
    text, used_llm, notes = generate_brief_text(
        facts,
        llm="gemini",
        reword_fn=lambda f, k: f"Buy LUCK today at target price 999! {DISCLAIMER}",
    )
    assert used_llm is False
    assert notes
    ok, _ = validate_brief(text, facts)
    assert ok


def test_render_1080x1080_png_card(tmp_db: Path, tmp_path: Path) -> None:
    _seed_sample_prices(tmp_db)
    facts = build_daily_facts("2026-12-15", db_path=tmp_db)
    out_png = tmp_path / "card.png"
    render_brief_card(facts, out_png)
    assert out_png.exists()
    with Image.open(out_png) as im:
        assert im.size == (1080, 1080)


def test_gemini_sends_key_in_header_not_url(tmp_db: Path, monkeypatch: object) -> None:
    _seed_sample_prices(tmp_db)
    facts = build_daily_facts("2026-12-15", db_path=tmp_db)
    captured: dict[str, object] = {}

    class FakeResp:
        def raise_for_status(self) -> None:
            return None

        def json(self) -> dict[str, object]:
            return {"candidates": [{"content": {"parts": [{"text": "ok"}]}}]}

    def fake_post(url: str, **kwargs: object) -> FakeResp:
        captured["url"] = url
        captured["headers"] = kwargs.get("headers")
        return FakeResp()

    monkeypatch.setattr("nabz.brief.llm.requests.post", fake_post)  # type: ignore[attr-defined]
    call_gemini_reword(facts, "test-dummy-token")
    assert "?key=" not in str(captured["url"])
    assert captured["headers"] == {"x-goog-api-key": "test-dummy-token"}

    def failing_post(f: object, k: str) -> str:
        raise RuntimeError("secret-token-should-not-leak")

    _text, used_llm, notes = generate_brief_text(facts, llm="gemini", reword_fn=failing_post)
    assert used_llm is False
    assert all("secret-token-should-not-leak" not in n for n in notes)
    assert any("RuntimeError" in n for n in notes)
