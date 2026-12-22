"""PSX public data portal ingestion for EOD prices, KSE-100 index, and financials."""

from __future__ import annotations

import json
import re
from datetime import UTC, datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from bs4 import BeautifulSoup

from nabz.db.schema import get_connection, init_db
from nabz.ingest.http_client import PoliteClient
from nabz.ingest.loader import (
    load_financials,
    load_index,
    load_prices,
    read_financials_seed,
    write_financials_seed,
)
from nabz.ingest.quality import write_coverage_reports
from nabz.paths import DB_PATH, DOCS_DIR, SEED_DATA_DIR

PSX_BASE = "https://dps.psx.com.pk"
COMPANY_URL_TMPL = f"{PSX_BASE}/company/{{symbol}}"
EOD_URL_TMPL = f"{PSX_BASE}/timeseries/eod/{{symbol}}"

try:
    PKT_TZ = ZoneInfo("Asia/Karachi")
except ZoneInfoNotFoundError:
    PKT_TZ = timezone(timedelta(hours=5))


def extract_ps_token(html: str) -> str | None:
    """Extract window.__ps._k request token from PSX HTML."""
    match = re.search(r"window\.__ps\s*=\s*(\{.*?\});", html)
    if not match:
        return None
    try:
        payload = json.loads(match.group(1))
        token = payload.get("_k")
        return str(token) if token else None
    except json.JSONDecodeError:
        return None


def parse_numeric_cell(text: str) -> float | None:
    """Parse PSX formatted number (e.g. '136,527,017' or '(1,234.5)') into float."""
    cleaned = text.strip()
    if not cleaned or cleaned in {"-", "--", "N/A", "n/a", "NA"}:
        return None
    negative = False
    if cleaned.startswith("(") and cleaned.endswith(")"):
        negative = True
        cleaned = cleaned[1:-1].strip()
    cleaned = cleaned.replace(",", "").replace("%", "").strip()
    try:
        val = float(cleaned)
    except ValueError:
        return None
    return -val if negative else val


def parse_eod_payload(symbol: str, payload: object) -> list[dict[str, object]]:
    """Parse PSX /timeseries/eod/{SYMBOL} JSON payload into price rows."""
    if not isinstance(payload, dict) or payload.get("status") != 1:
        return []
    raw_data = payload.get("data")
    if not isinstance(raw_data, list):
        return []
    rows: list[dict[str, object]] = []
    for entry in raw_data:
        if not isinstance(entry, list) or len(entry) < 2:
            continue
        ts = float(entry[0])
        close = float(entry[1])
        volume = int(float(entry[2])) if len(entry) > 2 and entry[2] is not None else None
        open_p = float(entry[3]) if len(entry) > 3 and entry[3] is not None else None
        dt = datetime.fromtimestamp(ts, tz=UTC).astimezone(PKT_TZ)
        rows.append(
            {
                "symbol": symbol,
                "date": dt.strftime("%Y-%m-%d"),
                "open": open_p,
                "high": None,
                "low": None,
                "close": close,
                "volume": volume,
            }
        )
    return rows


def parse_company_financials(
    symbol: str,
    html: str,
    source_url: str,
) -> list[dict[str, object]]:
    """Parse annual Revenue/Sales and Net Profit (in PKR '000) from PSX #financials."""
    soup = BeautifulSoup(html, "html.parser")
    fin_section = soup.select_one("#financials")
    if fin_section is None:
        return []

    annual_table = None
    for tbl in fin_section.select("table"):
        headers = [
            th.get_text(" ", strip=True)
            for th in tbl.select("tr:first-child th, tr:first-child td")
        ]
        if any(re.fullmatch(r"20\d{2}", h) for h in headers):
            annual_table = tbl
            break
    if annual_table is None:
        return []

    rows = annual_table.select("tr")
    if len(rows) < 2:
        return []

    header_cells = [c.get_text(" ", strip=True) for c in rows[0].select("th, td")]
    year_cols: dict[int, int] = {}
    for idx, cell in enumerate(header_cells):
        if re.fullmatch(r"20\d{2}", cell):
            year_cols[idx] = int(cell)

    if not year_cols:
        return []

    by_year: dict[int, dict[str, object]] = {
        yr: {
            "symbol": symbol,
            "fiscal_year": yr,
            "revenue": None,
            "net_profit": None,
            "total_assets": None,
            "total_liabilities": None,
            "total_equity": None,
            "current_assets": None,
            "current_liabilities": None,
            "total_debt": None,
            "source": f"{source_url} (PKR '000)",
            "verified": 0,
        }
        for yr in year_cols.values()
    }

    for tr in rows[1:]:
        cells = [c.get_text(" ", strip=True) for c in tr.select("th, td")]
        if not cells:
            continue
        label = cells[0].lower()
        target_field: str | None = None
        rev_keys = ("sales", "revenue", "total income", "mark-up", "interest earned")
        np_keys = ("profit after tax", "net profit", "profit/(loss) after tax")
        if any(k in label for k in rev_keys):
            target_field = "revenue"
        elif any(k in label for k in np_keys):
            target_field = "net_profit"

        if target_field is None:
            continue

        for col_idx, yr in year_cols.items():
            if col_idx < len(cells):
                val = parse_numeric_cell(cells[col_idx])
                if by_year[yr][target_field] is None:
                    by_year[yr][target_field] = val

    return [r for r in by_year.values() if r["revenue"] is not None or r["net_profit"] is not None]


def run_ingestion(
    use_cache: bool = True,
    db_path: Path = DB_PATH,
    docs_dir: Path = DOCS_DIR,
    seed_dir: Path = SEED_DATA_DIR,
    client: PoliteClient | None = None,
) -> dict[str, object]:
    """Run polite PSX ingestion for universe prices, KSE-100 index, and financials."""
    init_db(db_path=db_path, universe_csv=seed_dir / "universe.csv")
    cli = client or PoliteClient()

    with get_connection(db_path) as conn:
        symbols = [
            r["symbol"]
            for r in conn.execute("SELECT symbol FROM dim_company ORDER BY symbol").fetchall()
        ]

    # Live session handshake to obtain fresh cookies + X-Req-Id token when fetching EOD
    req_headers: dict[str, str] = {}
    handshake_res = cli.get(COMPANY_URL_TMPL.format(symbol=symbols[0]), use_cache=False)
    handshake_status = handshake_res.status_code
    if handshake_res.ok:
        token = extract_ps_token(handshake_res.text())
        if token:
            req_headers = {
                "X-Req-Id": token,
                "X-Requested-With": "XMLHttpRequest",
                "Accept": "application/json",
                "Referer": COMPANY_URL_TMPL.format(symbol=symbols[0]),
            }
    handshake_has_token = bool(req_headers.get("X-Req-Id"))

    all_price_rows: list[dict[str, object]] = []
    all_fin_rows: list[dict[str, object]] = []
    failed_symbols: list[str] = []
    first_eod_error: dict[str, object] | None = None

    for sym in symbols:
        # 1. EOD prices
        eod_url = EOD_URL_TMPL.format(symbol=sym)
        eod_res = cli.get(eod_url, use_cache=use_cache, headers=req_headers)
        if eod_res.ok:
            try:
                all_price_rows.extend(parse_eod_payload(sym, eod_res.json()))
            except json.JSONDecodeError as exc:
                failed_symbols.append(sym)
                if first_eod_error is None:
                    first_eod_error = {
                        "symbol": sym,
                        "status": eod_res.status_code,
                        "error": str(exc),
                        "snippet": eod_res.text()[:160],
                    }
        else:
            failed_symbols.append(sym)
            if first_eod_error is None:
                first_eod_error = {
                    "symbol": sym,
                    "status": eod_res.status_code,
                    "error": eod_res.error,
                    "snippet": eod_res.text()[:160],
                }

        # 2. Company page financial highlights
        comp_url = COMPANY_URL_TMPL.format(symbol=sym)
        comp_res = cli.get(comp_url, use_cache=use_cache)
        if comp_res.ok:
            all_fin_rows.extend(parse_company_financials(sym, comp_res.text(), comp_url))

    # 3. KSE-100 index EOD series
    index_rows: list[dict[str, object]] = []
    idx_res = cli.get(
        EOD_URL_TMPL.format(symbol="KSE100"),
        use_cache=use_cache,
        headers=req_headers,
    )
    if idx_res.ok:
        try:
            for item in parse_eod_payload("KSE100", idx_res.json()):
                index_rows.append(
                    {"index_name": "KSE100", "date": item["date"], "close": item["close"]}
                )
        except json.JSONDecodeError:
            pass

    price_stats = load_prices(all_price_rows, db_path=db_path)
    index_stats = load_index(index_rows, db_path=db_path)

    fin_seed_path = seed_dir / "financials_seed.csv"
    if all_fin_rows:
        write_financials_seed(all_fin_rows, csv_path=fin_seed_path)
    seed_rows = read_financials_seed(csv_path=fin_seed_path)
    fin_loaded = load_financials(seed_rows, db_path=db_path)

    write_coverage_reports(
        db_path=db_path,
        docs_dir=docs_dir,
        duplicates_rejected=price_stats.duplicates_rejected + index_stats.duplicates_rejected,
        negatives_rejected=price_stats.negatives_rejected + index_stats.negatives_rejected,
    )

    return {
        "symbols": len(symbols),
        "handshake_status": handshake_status,
        "handshake_has_token": handshake_has_token,
        "failed_eod_symbols": failed_symbols,
        "first_eod_error": first_eod_error,
        "prices_inserted": price_stats.inserted,
        "index_inserted": index_stats.inserted,
        "financial_rows_loaded": fin_loaded,
        "duplicates_rejected": price_stats.duplicates_rejected + index_stats.duplicates_rejected,
        "negatives_rejected": price_stats.negatives_rejected + index_stats.negatives_rejected,
    }
