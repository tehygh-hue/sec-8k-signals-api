"""SEC EDGAR client — official keyless JSON endpoints + short TTL cache.

Three public, free, no-login SEC EDGAR endpoints (SEC fair-access policy):

  * Submissions JSON   GET https://data.sec.gov/submissions/CIK##########.json
                        Company metadata + ``filings.recent`` (the latest ~1,000
                        filings with form type, filing date, report date and —
                        for Form 8-K — the structured ``items`` field such as
                        ``"1.05,9.01"``).
  * Company tickers    GET https://www.sec.gov/files/company_tickers.json
                        Ticker -> CIK lookup (10,000+ listed companies).
  * Full-text search   GET https://efts.sec.gov/LATEST/search-index
                        EDGAR full-text search (``q="Item 1.05"``, forms=8-K,
                        custom date range). Used for market-wide scans across
                        every filer without knowing the CIK in advance.

Every request carries a declarative ``User-Agent`` header as required by the
SEC Internet Security Policy (https://www.sec.gov/privacy#dissemination).
Nothing is stored; responses are cached in-process for a short TTL.
"""

from __future__ import annotations

import os
import re
import threading
import time
from typing import Any

import httpx

USER_AGENT = os.environ.get("SEC_EDGAR_USER_AGENT") or (
    "sec-8k-signal-api/1.0 (contact: admin@sec8k-signals.example)"
)
SUBMISSIONS_URL = "https://data.sec.gov/submissions/CIK{cik10}.json"
TICKERS_URL = "https://www.sec.gov/files/company_tickers.json"
EFTS_URL = "https://efts.sec.gov/LATEST/search-index"

# EDGAR full-text search returns at most 100 hits per page regardless of `size`.
EFTS_PAGE_SIZE = 100
# Be polite: never fetch more than this many pages (500 hits) for one market scan.
EFTS_MAX_PAGES = 5

_MISSING = object()
_CIK_RE = re.compile(r"^(?:CIK)?\s*(\d{1,10})$", re.IGNORECASE)
_DISPLAY_RE = re.compile(
    r"^(?P<name>.*?)\s*\((?P<tickers>[^()]*)\)\s*\(CIK\s+(?P<cik>\d+)\)\s*$"
)


class SourceError(Exception):
    """An upstream SEC EDGAR endpoint failed or returned an unusable response."""


class UpstreamInputError(ValueError):
    """The upstream explicitly rejected the input (unknown ticker / CIK, HTTP 404)."""


class TTLCache:
    """Tiny thread-safe in-process cache with per-entry expiry."""

    def __init__(self) -> None:
        self._data: dict[Any, tuple[float, Any]] = {}
        self._lock = threading.Lock()

    def get(self, key: Any) -> Any:
        with self._lock:
            item = self._data.get(key)
            if item is None:
                return _MISSING
            expires_at, value = item
            if expires_at <= time.monotonic():
                self._data.pop(key, None)
                return _MISSING
            return value

    def set(self, key: Any, value: Any, ttl: float) -> None:
        if ttl <= 0:
            return
        with self._lock:
            self._data[key] = (time.monotonic() + ttl, value)

    def clear(self) -> None:
        with self._lock:
            self._data.clear()

    def __len__(self) -> int:
        with self._lock:
            return len(self._data)


def _env_float(name: str, default: float) -> float:
    raw = os.environ.get(name)
    if raw is None or str(raw).strip() == "":
        return default
    try:
        return float(raw)
    except ValueError:
        return default


_CACHE = TTLCache()


def clear_cache() -> None:
    _CACHE.clear()


def _short_error(resp: httpx.Response) -> str:
    try:
        body = resp.json()
        if isinstance(body, dict):
            return str(body.get("message") or body.get("error") or body)[:200]
        return str(body)[:200]
    except ValueError:
        return (resp.text or "").strip()[:200]


def normalize_cik(value: Any) -> str:
    """Return a zero-padded 10-digit CIK string, or raise ``UpstreamInputError``."""
    text = str(value or "").strip()
    match = _CIK_RE.match(text)
    if not match:
        raise UpstreamInputError(
            f"Invalid CIK `{text}`. Use 1–10 digits (e.g. `320193` or `0000320193`)."
        )
    digits = match.group(1).lstrip("0") or "0"
    if len(digits) > 10:
        raise UpstreamInputError(f"Invalid CIK `{text}`: too many digits.")
    return digits.zfill(10)


def parse_display_name(display: str, cik_fallback: str | None = None) -> dict[str, Any]:
    """Parse an EDGAR FTS ``display_names`` entry.

    Example: ``"UNITED NATURAL FOODS INC  (UNFI)  (CIK 0001020859)"`` or
    ``"BNB Standard Corp  (BNC, BNCWW, BNCWZ)  (CIK 0001482541)"``.
    """
    text = str(display or "").strip()
    match = _DISPLAY_RE.match(text)
    if match:
        name = match.group("name").strip()
        tickers = [
            t.strip().upper()
            for t in match.group("tickers").split(",")
            if t.strip() and t.strip().upper() not in ("N/A", "-")
        ]
        cik = match.group("cik").zfill(10)
    else:
        name = text
        tickers = []
        cik = str(cik_fallback or "").zfill(10) if cik_fallback else ""
    return {"name": name or None, "tickers": tickers, "cik": cik}


def _parse_efts_hit(hit: dict[str, Any]) -> dict[str, Any]:
    """Normalize one ``hits.hits[]`` item from EDGAR full-text search."""
    source = hit.get("_source") if isinstance(hit.get("_source"), dict) else {}
    hit_id = str(hit.get("_id") or "")
    if ":" in hit_id:
        id_adsh, doc = hit_id.split(":", 1)
    else:
        id_adsh, doc = hit_id, None
    adsh = str(source.get("adsh") or id_adsh or "")
    ciks = [str(c).zfill(10) for c in (source.get("ciks") or []) if str(c).strip()]
    primary_cik = ciks[0] if ciks else ""

    display_names = source.get("display_names") or []
    parsed = parse_display_name(display_names[0], primary_cik) if display_names else {
        "name": None, "tickers": [], "cik": primary_cik,
    }
    cik = parsed["cik"] or primary_cik
    ticker_list = parsed["tickers"]

    items = source.get("items")
    if isinstance(items, str):
        items = [p.strip() for p in items.split(",") if p.strip()]
    elif not isinstance(items, list):
        items = []
    items = [str(i).strip() for i in items if str(i).strip()]

    locations = source.get("biz_locations") or []
    sics = source.get("sics") or []

    return {
        "cik": cik,
        "company_name": parsed["name"],
        "ticker": ticker_list[0] if ticker_list else None,
        "tickers": ticker_list,
        "accessionNumber": adsh,
        "form": str(source.get("form") or source.get("file_type") or ""),
        "file_type": source.get("file_type"),
        "root_forms": source.get("root_forms") or [],
        "filingDate": source.get("file_date"),
        "reportDate": source.get("period_ending"),
        "items": items,
        "primaryDocument": doc,
        "sic": str(sics[0]) if sics else None,
        "location": str(locations[0]) if locations else None,
    }


class SourceClient:
    """httpx-backed client for SEC EDGAR submissions, tickers and full-text search."""

    def __init__(self, http: httpx.Client, cache: TTLCache | None = None) -> None:
        self.http = http
        self.cache = cache if cache is not None else _CACHE
        self.submissions_requests = 0
        self.tickers_requests = 0
        self.efts_requests = 0

    # ------------------------------------------------------------------ #
    # Company tickers (ticker -> CIK)
    # ------------------------------------------------------------------ #
    def company_tickers(self) -> dict[str, Any]:
        key = ("tickers",)
        cached = self.cache.get(key)
        if cached is not _MISSING:
            return cached

        try:
            resp = self.http.get(TICKERS_URL)
        except httpx.HTTPError as exc:
            raise SourceError(f"SEC company_tickers request failed: {exc.__class__.__name__}: {exc}") from exc
        self.tickers_requests += 1

        if resp.status_code == 403 or resp.status_code == 429:
            raise SourceError(
                f"SEC EDGAR refused the company_tickers request (HTTP {resp.status_code}). "
                "Ensure SEC_EDGAR_USER_AGENT is set to a descriptive agent with a contact email."
            )
        if resp.status_code != 200:
            raise SourceError(f"SEC company_tickers returned HTTP {resp.status_code}: {_short_error(resp)}")
        try:
            data = resp.json()
        except ValueError as exc:
            raise SourceError("SEC company_tickers returned invalid JSON.") from exc
        if not isinstance(data, dict):
            raise SourceError("SEC company_tickers returned an unexpected shape.")

        by_ticker: dict[str, dict[str, Any]] = {}
        for entry in data.values():
            if not isinstance(entry, dict):
                continue
            ticker = str(entry.get("ticker") or "").strip().upper()
            cik_str = entry.get("cik_str")
            if not ticker or cik_str is None:
                continue
            try:
                cik10 = str(int(cik_str)).zfill(10)
            except (TypeError, ValueError):
                continue
            by_ticker[ticker] = {
                "ticker": ticker,
                "cik": cik10,
                "cik_str": int(cik_str),
                "title": str(entry.get("title") or "").strip() or None,
            }

        payload = {"count": len(by_ticker), "by_ticker": by_ticker}
        self.cache.set(key, payload, _env_float("TICKERS_CACHE_TTL_SECONDS", 86400.0))
        return payload

    def resolve_ticker(self, ticker: str) -> dict[str, Any]:
        """Resolve a stock ticker to a zero-padded CIK via SEC company_tickers.json."""
        raw = str(ticker or "").strip().upper()
        if not raw:
            raise UpstreamInputError("`ticker` must not be blank.")
        table = self.company_tickers()["by_ticker"]
        entry = table.get(raw)
        if entry is None and "." in raw:
            entry = table.get(raw.replace(".", "-"))
        if entry is None:
            raise UpstreamInputError(
                f"Unknown ticker `{raw}` in SEC company_tickers.json. "
                "Use the SEC ticker spelling (e.g. `BRK-B`) or pass `cik` instead."
            )
        return {
            "cik": entry["cik"],
            "ticker": entry["ticker"],
            "name": entry["title"],
            "resolved_by": "ticker",
        }

    # ------------------------------------------------------------------ #
    # Submissions JSON for one CIK
    # ------------------------------------------------------------------ #
    def submissions(self, cik: str) -> dict[str, Any]:
        cik10 = normalize_cik(cik)
        key = ("submissions", cik10)
        cached = self.cache.get(key)
        if cached is not _MISSING:
            return cached

        url = SUBMISSIONS_URL.format(cik10=cik10)
        try:
            resp = self.http.get(url)
        except httpx.HTTPError as exc:
            raise SourceError(f"SEC submissions request failed: {exc.__class__.__name__}: {exc}") from exc
        self.submissions_requests += 1

        if resp.status_code == 404:
            raise UpstreamInputError(f"SEC EDGAR has no company submissions JSON for CIK {cik10}.")
        if resp.status_code in (403, 429):
            raise SourceError(
                f"SEC EDGAR refused the submissions request (HTTP {resp.status_code}). "
                "Ensure SEC_EDGAR_USER_AGENT is set to a descriptive agent with a contact email."
            )
        if resp.status_code != 200:
            raise SourceError(f"SEC submissions returned HTTP {resp.status_code}: {_short_error(resp)}")
        try:
            data = resp.json()
        except ValueError as exc:
            raise SourceError("SEC submissions returned invalid JSON.") from exc
        recent = (data.get("filings") or {}).get("recent") if isinstance(data, dict) else None
        if not isinstance(data, dict) or not isinstance(recent, dict):
            raise SourceError("SEC submissions returned an unexpected shape.")

        self.cache.set(key, data, _env_float("SUBMISSIONS_CACHE_TTL_SECONDS", 300.0))
        return data

    # ------------------------------------------------------------------ #
    # EDGAR full-text search (market-wide)
    # ------------------------------------------------------------------ #
    def efts_search(
        self,
        query: str,
        start_date: str,
        end_date: str,
        *,
        forms: str = "8-K",
        from_: int = 0,
    ) -> dict[str, Any]:
        """Run one EDGAR full-text search page (100 hits max per page)."""
        key = ("efts", query, forms, start_date, end_date, int(from_))
        cached = self.cache.get(key)
        if cached is not _MISSING:
            return cached

        params = {
            "q": query,
            "forms": forms,
            "dateRange": "custom",
            "startdt": start_date,
            "enddt": end_date,
            "from": str(int(from_)),
            "size": str(EFTS_PAGE_SIZE),
        }
        # EDGAR full-text search occasionally answers HTTP 500 transiently; retry twice.
        resp: httpx.Response | None = None
        for attempt in range(3):
            try:
                resp = self.http.get(EFTS_URL, params=params)
            except httpx.HTTPError as exc:
                if attempt < 2:
                    time.sleep(0.5 * (attempt + 1))
                    continue
                raise SourceError(f"SEC EDGAR full-text search failed: {exc.__class__.__name__}: {exc}") from exc
            self.efts_requests += 1
            if resp.status_code in (500, 502, 503, 504) and attempt < 2:
                time.sleep(0.5 * (attempt + 1))
                continue
            break
        assert resp is not None

        if resp.status_code in (403, 429):
            raise SourceError(
                f"SEC EDGAR refused the full-text search request (HTTP {resp.status_code}). "
                "Ensure SEC_EDGAR_USER_AGENT is set to a descriptive agent with a contact email."
            )
        if resp.status_code != 200:
            raise SourceError(f"SEC EDGAR full-text search returned HTTP {resp.status_code}: {_short_error(resp)}")
        try:
            data = resp.json()
        except ValueError as exc:
            raise SourceError("SEC EDGAR full-text search returned invalid JSON.") from exc

        hits_block = data.get("hits") if isinstance(data, dict) else None
        raw_hits = hits_block.get("hits") if isinstance(hits_block, dict) else None
        if not isinstance(raw_hits, list):
            raise SourceError("SEC EDGAR full-text search returned an unexpected shape.")

        total_block = hits_block.get("total")
        if isinstance(total_block, dict):
            total = int(total_block.get("value") or 0)
        else:
            total = int(total_block or 0)

        hits = [_parse_efts_hit(h) for h in raw_hits if isinstance(h, dict)]
        payload = {
            "total": total,
            "from": int(from_),
            "hits": hits,
            "took_ms": data.get("took"),
        }
        self.cache.set(key, payload, _env_float("EFTS_CACHE_TTL_SECONDS", 300.0))
        return payload
