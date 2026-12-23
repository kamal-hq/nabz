"""Phase 2 tests: polite HTTP client, ingestion validation, and quality reports."""

from __future__ import annotations

from pathlib import Path

from nabz.db.schema import get_connection
from nabz.ingest.http_client import PoliteClient
from nabz.ingest.loader import load_index, load_prices
from nabz.ingest.psx import parse_company_financials, parse_eod_payload
from nabz.ingest.quality import analyze_quality, write_coverage_reports


def test_negative_prices_and_duplicate_keys_rejected(tmp_db: Path) -> None:
    rows = [
        {"symbol": "LUCK", "date": "2026-12-01", "open": 418.0, "close": 419.5, "volume": 1000},
        {"symbol": "LUCK", "date": "2026-12-01", "open": 418.0, "close": 420.0, "volume": 1200},
        {"symbol": "LUCK", "date": "2026-12-02", "open": 419.0, "close": -5.0, "volume": 500},
        {"symbol": "LUCK", "date": "2026-12-03", "open": 419.0, "close": 421.0, "volume": -10},
    ]
    stats = load_prices(rows, db_path=tmp_db)
    assert stats.inserted == 1
    assert stats.duplicates_rejected == 1
    assert stats.negatives_rejected == 2

    # Reloading same row rejects as duplicate against DB
    stats2 = load_prices([rows[0]], db_path=tmp_db)
    assert stats2.inserted == 0
    assert stats2.duplicates_rejected == 1


def test_quality_flags_trading_gaps_and_40pct_moves_without_mutation(
    tmp_db: Path, tmp_path: Path
) -> None:
    load_index(
        [
            {"index_name": "KSE100", "date": "2026-12-01", "close": 170000.0},
            {"index_name": "KSE100", "date": "2026-12-02", "close": 170500.0},
            {"index_name": "KSE100", "date": "2026-12-03", "close": 171000.0},
        ],
        db_path=tmp_db,
    )
    # LUCK misses 2026-12-02 (gap = 1) and jumps +50% on 2026-12-03 (>40%)
    load_prices(
        [
            {"symbol": "LUCK", "date": "2026-12-01", "close": 100.0, "volume": 1000},
            {"symbol": "LUCK", "date": "2026-12-03", "close": 150.0, "volume": 2000},
        ],
        db_path=tmp_db,
    )
    report = analyze_quality(db_path=tmp_db)
    assert report["negative_rows"] == 0
    assert len(report["move_flags"]) == 1
    flag = report["move_flags"][0]
    assert flag.symbol == "LUCK"
    assert flag.date == "2026-12-03"
    assert round(flag.pct_change, 4) == 0.50

    luck_cov = next(s for s in report["per_symbol"] if s["symbol"] == "LUCK")
    assert luck_cov["trading_day_gaps"] == 1
    assert luck_cov["moves_over_40pct"] == 1

    # Raw price in DB remains untouched
    with get_connection(tmp_db) as conn:
        row = conn.execute(
            "SELECT close FROM fact_price_daily WHERE symbol = 'LUCK' AND date = '2026-12-03'"
        ).fetchone()
    assert row["close"] == 150.0

    docs_dir = tmp_path / "docs"
    write_coverage_reports(db_path=tmp_db, docs_dir=docs_dir)
    assert (docs_dir / "coverage.md").exists()
    assert (docs_dir / "manual_financials_todo.md").exists()
    assert "LUCK" in (docs_dir / "coverage.md").read_text(encoding="utf-8")


def test_robots_disallow_and_cache_behavior(tmp_path: Path) -> None:
    class FakeResp:
        def __init__(self, status_code: int, text: str) -> None:
            self.status_code = status_code
            self.text = text
            self.content = text.encode("utf-8")

    class FakeSession:
        def __init__(self) -> None:
            self.headers: dict[str, str] = {}
            self.calls: list[str] = []

        def get(self, url: str, **kwargs: object) -> FakeResp:
            self.calls.append(url)
            if url.endswith("/robots.txt"):
                return FakeResp(200, "User-agent: *\nDisallow: /private/\n")
            return FakeResp(200, '{"ok": true}')

    sess = FakeSession()
    client = PoliteClient(
        cache_dir=tmp_path / "raw",
        min_interval_seconds=0.0,
        session=sess,  # type: ignore[arg-type]
    )
    blocked = client.get("https://example.test/private/data")
    assert blocked.blocked_by_robots is True
    assert not blocked.ok

    ok1 = client.get("https://example.test/public/data")
    assert ok1.ok and not ok1.from_cache
    ok2 = client.get("https://example.test/public/data")
    assert ok2.ok and ok2.from_cache
    assert sess.calls.count("https://example.test/public/data") == 1


def test_parse_eod_and_company_financials() -> None:
    payload = {"status": 1, "data": [[1797332400, 419.3, 565910, 419.0]]}
    rows = parse_eod_payload("LUCK", payload)
    assert len(rows) == 1
    assert rows[0]["symbol"] == "LUCK"
    assert rows[0]["close"] == 419.3
    assert rows[0]["volume"] == 565910
    assert rows[0]["open"] == 419.0
    assert rows[0]["high"] is None

    html = """
    <div id="financials">
      <table>
        <tr><th></th><th>2025</th><th>2024</th></tr>
        <tr><td>Sales</td><td>100,000</td><td>90,000</td></tr>
        <tr><td>Profit after Taxation</td><td>(5,000)</td><td>12,500</td></tr>
      </table>
    </div>
    """
    fin = parse_company_financials("LUCK", html, "https://dps.psx.com.pk/company/LUCK")
    by_yr = {r["fiscal_year"]: r for r in fin}
    assert by_yr[2025]["revenue"] == 100000.0
    assert by_yr[2025]["net_profit"] == -5000.0
    assert by_yr[2024]["net_profit"] == 12500.0
    assert by_yr[2025]["total_equity"] is None


def test_ssrf_guard_and_max_response_bytes(tmp_path: Path) -> None:
    class BigResp:
        def __init__(self, status_code: int, payload: bytes) -> None:
            self.status_code = status_code
            self.content = payload
            self.text = payload.decode("utf-8", errors="replace")

    class FakeSession:
        def __init__(self) -> None:
            self.headers: dict[str, str] = {}
            self.calls: list[str] = []

        def get(self, url: str, **kwargs: object) -> BigResp:
            self.calls.append(url)
            if url.endswith("/robots.txt"):
                return BigResp(404, b"")
            return BigResp(200, b"x" * 2048)

    sess = FakeSession()
    client = PoliteClient(
        cache_dir=tmp_path / "raw",
        min_interval_seconds=0.0,
        max_response_bytes=1024,
        session=sess,  # type: ignore[arg-type]
    )
    for bad_url in (
        "http://169.254.169.254/latest/meta-data/",
        "http://127.0.0.1:8000/",
        "file:///etc/passwd",
        "http://localhost/admin",
    ):
        res = client.get(bad_url)
        assert not res.ok and res.error is not None
    assert sess.calls == []

    oversized = client.get("https://example.test/huge")
    assert not oversized.ok
    assert oversized.error == "Response exceeded max_response_bytes limit"
