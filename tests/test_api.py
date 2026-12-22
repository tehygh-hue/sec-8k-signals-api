"""pytest suite for the SEC EDGAR 8-K Material Event & Risk Signal API.

- Unit tests: Form 8-K item-code parsing, event/company scoring math and alert
  bands (deterministic).
- Integration tests: FastAPI endpoints with SEC EDGAR (submissions JSON, company
  tickers, full-text search) mocked through ``httpx.MockTransport`` using
  fixtures captured from the live SEC endpoints.
- Live smoke tests (``@pytest.mark.live``): hit the real SEC EDGAR endpoints
  through the running app. Deselect with ``-m "not live"``.
"""

from __future__ import annotations

import json
import re
from collections import defaultdict
from pathlib import Path
from typing import Any

import httpx
import pytest
from fastapi.testclient import TestClient

from app.main import app, get_source_client
from app.scoring import (
    ALERT_CRITICAL,
    ALERT_HIGH,
    ALERT_INFO,
    ALERT_LOW,
    ALERT_MEDIUM,
    COMPANY_REPEAT_BONUS,
    COMPANY_REPEAT_BONUS_CAP,
    COMPANY_REPEAT_MIN_SCORE,
    EVENT_ACCUMULATION_FACTOR,
    ITEM_CATALOG,
    ROUTINE_ITEM_CODES,
    InputError,
    alert_level_for_score,
    compute_event_score,
    normalize_item_codes,
    normalize_item_filter,
    scoring_model,
)
from app.sources import (
    USER_AGENT,
    SourceClient,
    clear_cache,
    normalize_cik,
    parse_display_name,
)

FIXTURES = Path(__file__).parent / "fixtures"


def _load(name: str) -> Any:
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


TICKERS = _load("tickers_sample.json")
SUBMISSIONS = {
    "0000320193": _load("submissions_aapl.json"),
    "0001020859": _load("submissions_unfi.json"),
}
EFTS_CYBER = _load("efts_cyber.json")
EFTS_EXEC = _load("efts_exec.json")

AS_OF = "2026-12-23"  # fixture capture date; makes mocked windows deterministic


# --------------------------------------------------------------------------- #
# Mock SEC EDGAR (same shapes as the real endpoints)
# --------------------------------------------------------------------------- #
class FakeSources:
    def __init__(self) -> None:
        self.calls: list[str] = []
        self.fail_hosts: set[str] = set()
        self.fail_status: dict[str, int] = {}
        self.transient_500: dict[str, int] = defaultdict(int)

    def handle(self, request: httpx.Request) -> httpx.Response:
        host = request.url.host or ""
        self.calls.append(f"{request.method} {host}{request.url.path}")
        if host in self.fail_hosts or "all" in self.fail_hosts:
            raise httpx.ConnectError("simulated upstream failure", request=request)
        if self.transient_500[host] > 0:
            self.transient_500[host] -= 1
            return httpx.Response(500, json={"message": "transient error"})
        if host in self.fail_status:
            return httpx.Response(self.fail_status[host], json={"message": "simulated failure"})

        if host == "www.sec.gov" and request.url.path == "/files/company_tickers.json":
            return httpx.Response(200, json=TICKERS)

        if host == "data.sec.gov":
            match = re.match(r"^/submissions/CIK(\d{10})\.json$", request.url.path)
            if match:
                data = SUBMISSIONS.get(match.group(1))
                if data is None:
                    return httpx.Response(404, json={"message": "not found"})
                return httpx.Response(200, json=data)

        if host == "efts.sec.gov" and request.url.path == "/LATEST/search-index":
            query = request.url.params.get("q", "")
            if "1.05" in query:
                fixture = EFTS_CYBER
            elif "5.02" in query:
                fixture = EFTS_EXEC
            else:
                return httpx.Response(200, json={"hits": {"total": {"value": 0}, "hits": []}})
            start = request.url.params.get("startdt", "")
            end = request.url.params.get("enddt", "")
            hits = [
                h
                for h in fixture["hits"]["hits"]
                if start <= str((h.get("_source") or {}).get("file_date") or "") <= end
            ]
            from_ = int(request.url.params.get("from", "0") or 0)
            page = hits[from_ : from_ + 100]
            return httpx.Response(
                200,
                json={"took": 5, "hits": {"total": {"value": len(hits), "relation": "eq"}, "hits": page}},
            )

        return httpx.Response(599, json={"error": f"unexpected {request.method} {host}{request.url.path}"})


@pytest.fixture(autouse=True)
def _clear_cache():
    clear_cache()
    yield
    clear_cache()


@pytest.fixture
def fake() -> FakeSources:
    return FakeSources()


@pytest.fixture
def client(fake: FakeSources):
    http = httpx.Client(transport=httpx.MockTransport(fake.handle), headers={"User-Agent": "pytest"})

    def _override():
        yield SourceClient(http)

    app.dependency_overrides[get_source_client] = _override
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()
    http.close()


# --------------------------------------------------------------------------- #
# Unit: item-code parsing
# --------------------------------------------------------------------------- #
def test_normalize_item_codes_from_edgar_string():
    assert normalize_item_codes("1.05,9.01") == ["1.05", "9.01"]
    assert normalize_item_codes("Item 1.05, 7.01") == ["1.05", "7.01"]
    assert normalize_item_codes("5.02;5.03") == ["5.02", "5.03"]
    assert normalize_item_codes("") == []
    assert normalize_item_codes(None) == []
    assert normalize_item_codes("1.1") == ["1.01"]  # normalized to X.XX


def test_normalize_item_codes_list_dedupe_and_ignore_invalid():
    assert normalize_item_codes(["1.05", "9.01", "1.05"]) == ["1.05", "9.01"]
    assert normalize_item_codes(["1.05", "bogus", "5.02"]) == ["1.05", "5.02"]


def test_normalize_item_filter_valid_and_invalid():
    assert normalize_item_filter(["1.05", "Item 5.02"]) == ["1.05", "5.02"]
    assert normalize_item_filter("1.05, 5.02") == ["1.05", "5.02"]
    assert normalize_item_filter(None) is None
    assert normalize_item_filter("") is None
    with pytest.raises(InputError):
        normalize_item_filter(["1.05", "not-a-code"])
    with pytest.raises(InputError):
        normalize_item_filter("1.05,foo")


# --------------------------------------------------------------------------- #
# Unit: alert bands & event scoring
# --------------------------------------------------------------------------- #
def test_alert_level_boundaries():
    assert alert_level_for_score(0) == ALERT_INFO
    assert alert_level_for_score(19) == ALERT_INFO
    assert alert_level_for_score(20) == ALERT_LOW
    assert alert_level_for_score(39) == ALERT_LOW
    assert alert_level_for_score(40) == ALERT_MEDIUM
    assert alert_level_for_score(59) == ALERT_MEDIUM
    assert alert_level_for_score(60) == ALERT_HIGH
    assert alert_level_for_score(79) == ALERT_HIGH
    assert alert_level_for_score(80) == ALERT_CRITICAL
    assert alert_level_for_score(100) == ALERT_CRITICAL


def test_event_score_cyber_incident_with_exhibits():
    out = compute_event_score(["1.05", "9.01"])
    assert out["event_severity_score"] == 92
    assert out["alert_level"] == ALERT_CRITICAL
    assert out["primary_category"] == "cyber_incident"
    assert out["categories"] == ["cyber_incident", "exhibits"]
    assert out["is_routine"] is False
    assert out["data_quality"] == "ok"
    assert out["score_breakdown"]["top_item_code"] == "1.05"
    assert out["score_breakdown"]["secondary_item_codes"] == []  # 9.01 is routine → no compounding
    assert out["summary_signals"][0].startswith("Item 1.05 — Material cybersecurity incident")
    assert [d["code"] for d in out["item_details"]] == ["1.05", "9.01"]


def test_event_score_earnings_is_routine_medium():
    out = compute_event_score(["2.02", "9.01"])
    assert out["event_severity_score"] == 50
    assert out["alert_level"] == ALERT_MEDIUM
    assert out["primary_category"] == "earnings"
    assert out["is_routine"] is True


def test_event_score_bankruptcy_is_100_critical():
    out = compute_event_score(["1.03"])
    assert out["event_severity_score"] == 100
    assert out["alert_level"] == ALERT_CRITICAL
    assert out["primary_category"] == "bankruptcy"


def test_event_score_compounds_two_material_items():
    out = compute_event_score(["1.01", "2.03"])
    # 65 + 0.15 * 55 = 73.25 -> 73
    assert out["event_severity_score"] == 73
    assert out["score_breakdown"]["top_item_code"] == "1.01"
    assert out["score_breakdown"]["secondary_item_codes"] == ["2.03"]
    assert out["score_breakdown"]["secondary_points"] == 8.25
    assert out["primary_category"] == "material_agreement"
    assert out["categories"] == ["material_agreement", "financing"]
    assert out["alert_level"] == ALERT_HIGH


def test_event_score_caps_at_100():
    out = compute_event_score(["1.05", "5.02"])
    # 92 + 0.15 * 62 = 101.3 -> capped at 100
    assert out["event_severity_score"] == 100
    assert out["score_breakdown"]["score_capped"] is True
    assert out["alert_level"] == ALERT_CRITICAL


def test_event_score_restatement_and_executive_change():
    restatement = compute_event_score(["4.02", "9.01"])
    assert restatement["event_severity_score"] == 90
    assert restatement["primary_category"] == "restatement"
    assert restatement["alert_level"] == ALERT_CRITICAL

    exec_change = compute_event_score(["5.02", "9.01"])
    assert exec_change["event_severity_score"] == 62
    assert exec_change["primary_category"] == "leadership_change"
    assert exec_change["alert_level"] == ALERT_HIGH
    assert exec_change["is_routine"] is False


def test_event_score_routine_companions_do_not_compound():
    out = compute_event_score(["7.01", "8.01", "9.01"])
    assert out["event_severity_score"] == 25
    assert out["alert_level"] == ALERT_LOW
    assert out["is_routine"] is True


def test_event_score_exhibits_only_is_info():
    out = compute_event_score(["9.01"])
    assert out["event_severity_score"] == 5
    assert out["alert_level"] == ALERT_INFO
    assert out["primary_category"] == "exhibits"
    assert out["is_routine"] is True


def test_event_score_missing_items():
    out = compute_event_score([])
    assert out["event_severity_score"] == 0
    assert out["alert_level"] == ALERT_INFO
    assert out["primary_category"] == "unspecified"
    assert out["data_quality"] == "items_missing"
    assert out["is_routine"] is False
    assert out["summary_signals"] == []
    assert out["score_breakdown"]["top_item_code"] is None


def test_event_score_unknown_item_code():
    out = compute_event_score(["9.99"])
    assert out["event_severity_score"] == 35
    assert out["alert_level"] == ALERT_LOW
    assert out["primary_category"] == "other"
    assert out["item_details"][0]["label"].startswith("Unclassified Form 8-K item 9.99")


def test_item_catalog_covers_official_form_8k_items():
    expected = {
        "1.01", "1.02", "1.03", "1.04", "1.05",
        "2.01", "2.02", "2.03", "2.04", "2.05", "2.06",
        "3.01", "3.02", "3.03", "4.01", "4.02",
        "5.01", "5.02", "5.03", "5.04", "5.05", "5.06", "5.07",
        "6.01", "6.02", "6.03", "6.04", "6.05", "7.01", "8.01", "9.01",
    }
    assert expected <= set(ITEM_CATALOG)
    assert ROUTINE_ITEM_CODES == {"2.02", "5.07", "6.01", "6.05", "7.01", "8.01", "9.01"}
    # Highest-severity items keep their expected ordering
    assert ITEM_CATALOG["1.03"]["base_score"] == 100
    assert ITEM_CATALOG["1.05"]["base_score"] == 92
    assert ITEM_CATALOG["4.02"]["base_score"] == 90
    assert ITEM_CATALOG["9.01"]["base_score"] == 5


def test_scoring_model_constants():
    model = scoring_model()
    assert model["accumulation_factor_event"] == EVENT_ACCUMULATION_FACTOR == 0.15
    assert model["company_repeat_bonus_per_event"] == COMPANY_REPEAT_BONUS == 2
    assert model["company_repeat_bonus_cap"] == COMPANY_REPEAT_BONUS_CAP == 10
    assert model["company_repeat_min_score"] == COMPANY_REPEAT_MIN_SCORE == 50
    assert model["alert_levels"]["critical"] == "80-100"


# --------------------------------------------------------------------------- #
# Unit: SEC source helpers
# --------------------------------------------------------------------------- #
def test_user_agent_is_descriptive_for_sec():
    assert "sec-8k-signal-api" in USER_AGENT
    assert len(USER_AGENT) > 10


def test_normalize_cik():
    assert normalize_cik("320193") == "0000320193"
    assert normalize_cik("0000320193") == "0000320193"
    assert normalize_cik("CIK0000320193") == "0000320193"
    with pytest.raises(ValueError):
        normalize_cik("AAPL")
    with pytest.raises(ValueError):
        normalize_cik("12345678901")


def test_parse_display_name_edgar_fts():
    p = parse_display_name("UNITED NATURAL FOODS INC  (UNFI)  (CIK 0001020859)")
    assert p == {"name": "UNITED NATURAL FOODS INC", "tickers": ["UNFI"], "cik": "0001020859"}

    multi = parse_display_name("BNB Standard Corp  (BNC, BNCWW, BNCWZ)  (CIK 0001482541)")
    assert multi["tickers"] == ["BNC", "BNCWW", "BNCWZ"]
    assert multi["cik"] == "0001482541"

    no_ticker = parse_display_name("Federal Home Loan Bank of New York  ()  (CIK 0001329842)")
    assert no_ticker["tickers"] == []
    assert no_ticker["cik"] == "0001329842"


def test_source_client_resolve_ticker_alias_and_cache():
    fake = FakeSources()
    http = httpx.Client(transport=httpx.MockTransport(fake.handle), headers={"User-Agent": "pytest"})
    sc = SourceClient(http)
    entry = sc.resolve_ticker("aapl")
    assert entry["cik"] == "0000320193"
    assert entry["ticker"] == "AAPL"
    assert sc.tickers_requests == 1

    # BRK.B alias → SEC spelling BRK-B
    brk = sc.resolve_ticker("BRK.B")
    assert brk["ticker"] == "BRK-B"
    assert sc.tickers_requests == 1  # tickers map served from cache
    with pytest.raises(ValueError):
        sc.resolve_ticker("ZZZZZ")
    http.close()


def test_source_client_efts_retries_transient_500():
    fake = FakeSources()
    fake.transient_500["efts.sec.gov"] = 1
    http = httpx.Client(transport=httpx.MockTransport(fake.handle), headers={"User-Agent": "pytest"})
    sc = SourceClient(http)
    page = sc.efts_search('"Item 1.05"', "2026-09-24", "2026-12-23")
    assert page["total"] == 8
    assert sc.efts_requests == 2  # first attempt 500, second succeeded
    http.close()


# --------------------------------------------------------------------------- #
# API: health, index, OpenAPI operationIds
# --------------------------------------------------------------------------- #
def test_health_and_index(client: TestClient, fake: FakeSources):
    h = client.get("/health").json()
    assert h["status"] == "ok"
    assert h["service"] == "sec-8k-signal-api"
    assert h["sources"] == ["sec_edgar_submissions", "sec_edgar_full_text_search", "sec_edgar_company_tickers"]

    idx = client.get("/").json()
    assert "POST /v1/company-events" in idx["endpoints"]
    assert "POST /v1/cyber-incidents" in idx["endpoints"]
    assert "POST /v1/executive-changes" in idx["endpoints"]
    assert idx["scoring"]["item_base_scores"]["1.05"]["base_score"] == 92
    assert idx["scoring"]["item_base_scores"]["4.02"]["base_score"] == 90
    assert "routine_item_codes" in idx["scoring"]
    assert fake.calls == []  # no upstream calls for health/index


def test_openapi_operation_ids_are_stable(client: TestClient):
    spec = client.get("/openapi.json").json()
    assert spec["openapi"].startswith("3.1")
    ops = {
        (method.upper(), path): op["operationId"]
        for path, item in spec["paths"].items()
        for method, op in item.items()
        if isinstance(op, dict) and "operationId" in op
    }
    assert ops[("GET", "/")] == "service_index"
    assert ops[("GET", "/health")] == "health_check"
    assert ops[("POST", "/v1/company-events")] == "company_8k_events"
    assert ops[("POST", "/v1/cyber-incidents")] == "cyber_incident_8k_events"
    assert ops[("POST", "/v1/executive-changes")] == "executive_change_8k_events"


def test_openapi_examples_are_valid(client: TestClient):
    spec = client.get("/openapi.json").json()
    for schema_name in ("CompanyEventsRequest", "CyberIncidentsRequest", "ExecutiveChangesRequest"):
        schema = spec["components"]["schemas"][schema_name]
        assert schema["examples"], f"{schema_name} has no examples"


# --------------------------------------------------------------------------- #
# API: POST /v1/company-events (mocked)
# --------------------------------------------------------------------------- #
def _post(client: TestClient, path: str, **body) -> dict[str, Any]:
    r = client.post(path, json=body)
    assert r.status_code == 200, r.text
    return r.json()


def test_company_events_aapl_full_summary(client: TestClient, fake: FakeSources):
    j = _post(client, "/v1/company-events", ticker="AAPL", days=730, limit=10, as_of=AS_OF)
    assert j["endpoint"] == "company_events"
    assert j["service"] == "sec-8k-signal-api"

    company = j["company"]
    assert company["cik"] == "0000320193"
    assert company["cik_int"] == 320193
    assert company["name"] == "Apple Inc."
    assert company["ticker"] == "AAPL"
    assert company["tickers"] == ["AAPL"]
    assert company["exchanges"] == ["Nasdaq"]
    assert int(company["sic"]) == 3571

    q = j["query"]
    assert q["ticker"] == "AAPL"
    assert q["days"] == 730
    assert q["as_of"] == AS_OF
    assert q["window_start"] == "2024-12-23"
    assert q["window_end"] == AS_OF
    assert q["sort"] == "date_desc"

    s = j["summary"]
    assert s["8k_filings_matched"] == 19
    assert s["events_returned"] == 10
    assert s["events_truncated"] is True
    assert s["non_routine_event_count"] == 7
    assert s["routine_event_count"] == 12
    assert s["material_event_count"] == 7
    assert s["max_event_severity_score"] == 62
    assert s["max_event_alert_level"] == "high"
    # company score: top 62 + min(10, 2 * 6) = 72
    assert s["company_risk_score"] == 72
    assert s["alert_level"] == "high"
    assert s["company_risk_breakdown"] == {
        "top_non_routine_event_score": 62,
        "additional_non_routine_events_ge_50": 6,
        "repeat_bonus_per_event": 2,
        "repeat_bonus_cap": 10,
        "repeat_bonus": 10,
        "raw_total": 72.0,
        "final_score": 72,
        "score_capped": False,
    }
    assert s["category_counts"] == {
        "other_events": 2,
        "earnings": 8,
        "leadership_change": 7,
        "shareholder_vote": 2,
    }
    assert s["item_counts"]["5.02"] == 7
    assert s["item_counts"]["2.02"] == 8
    assert s["item_counts"]["9.01"] == 11
    assert s["latest_material_event"]["filing_date"] == "2026-09-01"
    assert s["latest_material_event"]["form"] == "8-K/A"
    assert s["latest_material_event"]["event_severity_score"] == 62
    assert len(s["summary_signals"]) >= 3
    assert "19 Form 8-K filing(s)" in s["summary_signals"][0]

    ev = j["evidence"]
    assert ev["sources_checked"] == ["sec_edgar_submissions"]
    assert ev["sources_failed"] == []
    assert ev["partial"] is False
    assert ev["tickers_requests"] == 1
    assert ev["submissions_requests"] == 1
    assert ev["efts_requests"] == 0
    assert ev["filings_scope"] == "filings.recent"
    assert ev["8k_filings_in_scope"] == 104
    assert ev["oldest_filing_date_in_scope"] == "2015-10-27"
    assert ev["8k_filings_in_window"] == 19
    assert ev["window_covers_scope"] is True
    assert j["scoring_model"]["accumulation_factor_event"] == 0.15
    assert "not investment" in j["disclaimer"]


def test_company_events_aapl_events_and_urls(client: TestClient):
    j = _post(client, "/v1/company-events", ticker="AAPL", days=730, limit=100, as_of=AS_OF)
    events = j["events"]
    assert len(events) == 19
    dates = [e["filing_date"] for e in events]
    assert dates == sorted(dates, reverse=True)
    assert dates[0] == "2026-11-09"
    assert dates[-1] == "2025-01-03"

    first = events[0]
    assert first["accession_number"] == "0001140361-26-042798"
    assert first["form"] == "8-K"
    assert first["is_amendment"] is False
    assert first["item_codes"] == ["8.01", "9.01"]
    assert first["primary_category"] == "other_events"
    assert first["event_severity_score"] == 25
    assert first["alert_level"] == "low"
    assert first["is_routine"] is True
    assert first["report_date"] == "2026-11-05"
    assert first["acceptance_datetime"] == "2026-11-09T21:30:40.000Z"
    assert first["filing_url"] == (
        "https://www.sec.gov/Archives/edgar/data/320193/000114036126042798/"
        "0001140361-26-042798-index.htm"
    )
    assert first["document_url"].endswith("/ef20085077_8k.htm")

    amend = next(e for e in events if e["filing_date"] == "2026-09-01")
    assert amend["form"] == "8-K/A"
    assert amend["is_amendment"] is True
    assert amend["item_codes"] == ["5.02"]
    assert amend["event_severity_score"] == 62
    assert amend["alert_level"] == "high"
    assert amend["primary_category"] == "leadership_change"
    assert amend["is_routine"] is False
    assert amend["summary_signals"][0].startswith("Item 5.02 — Director or officer")

    earnings = next(e for e in events if e["filing_date"] == "2026-11-02")
    assert earnings["item_codes"] == ["2.02", "9.01"]
    assert earnings["event_severity_score"] == 50
    assert earnings["alert_level"] == "medium"
    assert earnings["is_routine"] is True
    assert earnings["score_breakdown"]["secondary_item_codes"] == []


def test_company_events_sort_and_filters(client: TestClient):
    j = _post(client, "/v1/company-events", ticker="AAPL", days=730, sort="severity_desc", limit=3, as_of=AS_OF)
    assert [e["event_severity_score"] for e in j["events"]] == [62, 62, 62]
    assert [e["filing_date"] for e in j["events"]] == ["2026-09-01", "2026-04-20", "2026-01-02"]

    j2 = _post(client, "/v1/company-events", ticker="AAPL", days=730, include_routine=False, limit=100, as_of=AS_OF)
    assert len(j2["events"]) == 7
    assert all("5.02" in e["item_codes"] for e in j2["events"])

    j3 = _post(client, "/v1/company-events", ticker="AAPL", days=730, min_severity_score=60, limit=100, as_of=AS_OF)
    assert len(j3["events"]) == 7

    j4 = _post(client, "/v1/company-events", ticker="AAPL", days=730, item_codes="5.02,1.05", limit=100, as_of=AS_OF)
    assert j4["query"]["item_codes"] == ["5.02", "1.05"]
    assert len(j4["events"]) == 7

    j5 = _post(client, "/v1/company-events", ticker="AAPL", days=730, item_codes=["1.05"], as_of=AS_OF)
    assert j5["events"] == []
    assert j5["summary"]["8k_filings_matched"] == 0
    assert j5["summary"]["company_risk_score"] == 0
    assert j5["summary"]["alert_level"] == "info"
    assert j5["summary"]["latest_material_event"] is None
    assert "No Form 8-K" in j5["summary"]["summary_signals"][0]

    j6 = _post(client, "/v1/company-events", ticker="AAPL", days=730, include_amendments=False, limit=100, as_of=AS_OF)
    assert len(j6["events"]) == 18
    assert all(e["is_amendment"] is False for e in j6["events"])


def test_company_events_unfi_cik_cyber_filter(client: TestClient, fake: FakeSources):
    j = _post(client, "/v1/company-events", cik="1020859", days=1825, item_codes=["1.05"], as_of=AS_OF)
    q = j["query"]
    assert q["cik"] == "0001020859"
    assert q["ticker"] == "UNFI"  # resolved from the submissions JSON, no ticker lookup needed
    company = j["company"]
    assert company["cik"] == "0001020859"
    assert company["name"] == "UNITED NATURAL FOODS INC"
    assert company["ticker"] == "UNFI"
    assert company["exchanges"] == ["NYSE"]
    assert int(company["sic"]) == 5141

    assert j["summary"]["8k_filings_matched"] == 1
    assert j["summary"]["company_risk_score"] == 92
    assert j["summary"]["alert_level"] == "critical"
    ev = j["events"][0]
    assert ev["filing_date"] == "2025-06-26"
    assert ev["report_date"] == "2025-06-21"
    assert ev["acceptance_datetime"] == "2025-06-26T20:46:51.000Z"
    assert ev["item_codes"] == ["1.05", "7.01"]
    assert ev["primary_category"] == "cyber_incident"
    assert ev["categories"] == ["cyber_incident", "regulation_fd"]
    assert ev["event_severity_score"] == 92
    assert ev["alert_level"] == "critical"
    assert ev["is_routine"] is False
    assert ev["score_breakdown"]["secondary_item_codes"] == []  # 7.01 routine → no compounding
    assert len(ev["summary_signals"]) == 2
    assert ev["filing_url"] == (
        "https://www.sec.gov/Archives/edgar/data/1020859/000102085925000036/"
        "0001020859-25-000036-index.htm"
    )
    assert ev["document_url"].endswith("/unfi-20250621.htm")

    assert j["evidence"]["tickers_requests"] == 0
    assert j["evidence"]["submissions_requests"] == 1
    assert j["evidence"]["resolved_by"] == "cik"
    assert all("1.05" in e["item_codes"] for e in j["events"])
    assert fake.calls == ["GET data.sec.gov/submissions/CIK0001020859.json"]


def test_company_events_limit_truncation(client: TestClient):
    j = _post(client, "/v1/company-events", ticker="AAPL", days=730, limit=2, as_of=AS_OF)
    assert len(j["events"]) == 2
    assert j["summary"]["events_returned"] == 2
    assert j["summary"]["events_truncated"] is True
    assert j["summary"]["8k_filings_matched"] == 19  # summary always covers all matched events


def test_company_events_identifier_and_validation_errors(client: TestClient, fake: FakeSources):
    r = client.post("/v1/company-events", json={"days": 30})
    assert r.status_code == 422

    r = client.post("/v1/company-events", json={"ticker": "ZZZZZ"})
    assert r.status_code == 422
    assert "Unknown ticker" in r.json()["detail"]

    # ticker resolves to a different CIK than the supplied CIK
    r = client.post("/v1/company-events", json={"ticker": "AAPL", "cik": "1020859"})
    assert r.status_code == 422
    assert "does not match" in r.json()["detail"]

    assert client.post("/v1/company-events", json={"ticker": "AAPL", "days": 0}).status_code == 422
    assert client.post("/v1/company-events", json={"ticker": "AAPL", "days": 1826}).status_code == 422
    assert client.post("/v1/company-events", json={"ticker": "AAPL", "limit": 0}).status_code == 422
    assert client.post("/v1/company-events", json={"ticker": "AAPL", "limit": 101}).status_code == 422
    assert client.post("/v1/company-events", json={"ticker": "AAPL", "sort": "bad"}).status_code == 422
    assert client.post("/v1/company-events", json={"ticker": "AAPL", "as_of": "not-a-date"}).status_code == 422
    assert client.post("/v1/company-events", json={"cik": "AAPL"}).status_code == 422

    calls_before = len(fake.calls)
    r = client.post("/v1/company-events", json={"ticker": "AAPL", "days": 30, "item_codes": ["nope"]})
    assert r.status_code == 422
    assert "Invalid Form 8-K item code" in r.json()["detail"]
    # schema/identifier validation happened before any SEC request; item code validation is
    # schema-level (no upstream call either)
    assert len(fake.calls) == calls_before


def test_company_events_unknown_cik_404_maps_to_422(client: TestClient):
    r = client.post("/v1/company-events", json={"cik": "999999999", "days": 30})
    assert r.status_code == 422
    assert "no company submissions JSON" in r.json()["detail"]


def test_company_events_submissions_failure_returns_503(client: TestClient, fake: FakeSources):
    fake.fail_hosts.add("data.sec.gov")
    r = client.post("/v1/company-events", json={"ticker": "AAPL", "days": 30, "as_of": AS_OF})
    assert r.status_code == 503
    assert "submissions" in r.json()["detail"]


def test_company_events_tickers_failure_returns_503(client: TestClient, fake: FakeSources):
    fake.fail_status["www.sec.gov"] = 403
    r = client.post("/v1/company-events", json={"ticker": "AAPL", "days": 30, "as_of": AS_OF})
    assert r.status_code == 503
    assert "403" in r.json()["detail"]


# --------------------------------------------------------------------------- #
# API: POST /v1/cyber-incidents (mocked)
# --------------------------------------------------------------------------- #
def test_cyber_market_scan(client: TestClient, fake: FakeSources):
    j = _post(client, "/v1/cyber-incidents", days=90, limit=25, as_of=AS_OF)
    assert j["endpoint"] == "cyber_incidents"
    assert j["company"] is None
    q = j["query"]
    assert q["scope"] == "market"
    assert q["item_code"] == "1.05"
    assert q["window_start"] == "2026-09-24"
    assert q["window_end"] == AS_OF

    s = j["summary"]
    assert s["source_mode"] == "edgar_full_text_search"
    assert s["total_matches"] == 8
    assert s["hits_scanned"] == 8
    assert s["search_truncated"] is False
    assert s["pages_scanned"] == 1
    assert s["events_matched"] == 3
    assert s["events_returned"] == 3
    assert s["events_truncated"] is False
    assert s["companies_affected"] == 3
    assert s["max_event_severity_score"] == 92
    assert s["alert_level"] == "critical"
    assert s["top_companies"][0]["ticker"] == "IBOC"
    assert s["top_companies"][0]["cik"] == "0000315709"
    assert "3 Item 1.05 Form 8-K filing(s) from 3 company(ies)" in s["summary_signals"][0]

    events = j["events"]
    assert [e["filing_date"] for e in events] == ["2026-12-08", "2026-12-07", "2026-10-13"]
    assert [e["ticker"] for e in events] == ["IBOC", "AGCO", "PARK"]
    first = events[0]
    assert first["company_name"] == "INTERNATIONAL BANCSHARES CORP"
    assert first["cik"] == "0000315709"
    assert first["tickers"] == ["IBOC"]
    assert first["item_codes"] == ["1.05"]
    assert first["event_severity_score"] == 92
    assert first["alert_level"] == "critical"
    assert first["primary_category"] == "cyber_incident"
    assert first["is_routine"] is False
    assert first["filing_url"] == (
        "https://www.sec.gov/Archives/edgar/data/315709/000110465926135614/"
        "0001104659-26-135614-index.htm"
    )
    assert first["document_url"] is not None and first["document_url"].endswith(".htm")

    ev = j["evidence"]
    assert ev["sources_checked"] == ["sec_edgar_full_text_search"]
    assert ev["sources_failed"] == []
    assert ev["partial"] is False
    assert ev["efts_requests"] == 1
    assert ev["efts_query"] == '"Item 1.05"'
    assert ev["efts_forms"] == "8-K"
    assert ev["efts_total_matches"] == 8
    assert ev["efts_hits_scanned"] == 8
    assert fake.calls and all(c.startswith("GET efts.sec.gov/LATEST/search-index") for c in fake.calls)


def test_cyber_market_window_filter(client: TestClient):
    # 7-day window ending 2026-09-30 → only the 2026-09-23 Astrana Health hit
    j = _post(client, "/v1/cyber-incidents", days=7, as_of="2026-09-30")
    assert j["query"]["window_start"] == "2026-09-23"
    assert j["summary"]["events_matched"] == 1
    ev = j["events"][0]
    assert ev["filing_date"] == "2026-09-23"
    assert ev["company_name"] == "Astrana Health, Inc."
    assert ev["ticker"] == "ASTH"
    assert ev["cik"] == "0001083446"
    assert ev["item_codes"] == ["1.05"]
    assert ev["event_severity_score"] == 92


def test_cyber_market_limit(client: TestClient):
    j = _post(client, "/v1/cyber-incidents", days=90, limit=1, as_of=AS_OF)
    assert len(j["events"]) == 1
    assert j["summary"]["events_matched"] == 3
    assert j["summary"]["events_returned"] == 1
    assert j["summary"]["events_truncated"] is True
    assert j["events_truncated"] is True


def test_cyber_company_unfi(client: TestClient, fake: FakeSources):
    j = _post(client, "/v1/cyber-incidents", ticker="UNFI", days=730, as_of=AS_OF)
    assert j["query"]["scope"] == "company"
    assert j["company"]["cik"] == "0001020859"
    assert j["company"]["name"] == "UNITED NATURAL FOODS INC"
    s = j["summary"]
    assert s["source_mode"] == "company_filings"
    assert s["events_matched"] == 1
    assert s["companies_affected"] == 1
    assert s["max_event_severity_score"] == 92
    assert s["alert_level"] == "critical"
    ev = j["events"][0]
    assert ev["cik"] == "0001020859"
    assert ev["company_name"] == "UNITED NATURAL FOODS INC"
    assert ev["ticker"] == "UNFI"
    assert ev["filing_date"] == "2025-06-26"
    assert ev["item_codes"] == ["1.05", "7.01"]
    assert ev["event_severity_score"] == 92
    assert j["evidence"]["sources_checked"] == ["sec_edgar_submissions"]
    assert j["evidence"]["tickers_requests"] == 1
    assert j["evidence"]["submissions_requests"] == 1
    assert j["evidence"]["efts_requests"] == 0
    assert j["evidence"]["8k_filings_in_scope"] == 143
    assert j["evidence"]["window_covers_scope"] is True


def test_cyber_company_unknown_ticker_422(client: TestClient):
    r = client.post("/v1/cyber-incidents", json={"ticker": "ZZZZZ"})
    assert r.status_code == 422
    assert "Unknown ticker" in r.json()["detail"]


def test_cyber_validation_errors(client: TestClient, fake: FakeSources):
    assert client.post("/v1/cyber-incidents", json={"days": 0}).status_code == 422
    assert client.post("/v1/cyber-incidents", json={"days": 731}).status_code == 422
    assert client.post("/v1/cyber-incidents", json={"limit": 101}).status_code == 422
    assert client.post("/v1/cyber-incidents", json={"sort": "nope"}).status_code == 422
    assert client.post("/v1/cyber-incidents", json={"cik": "abc"}).status_code == 422
    assert fake.calls == []


def test_cyber_efts_failure_returns_503(client: TestClient, fake: FakeSources):
    fake.fail_status["efts.sec.gov"] = 403
    r = client.post("/v1/cyber-incidents", json={"days": 90, "as_of": AS_OF})
    assert r.status_code == 503
    assert "403" in r.json()["detail"]


def test_cyber_efts_transient_500_retry_succeeds(client: TestClient, fake: FakeSources):
    fake.transient_500["efts.sec.gov"] = 1
    j = _post(client, "/v1/cyber-incidents", days=90, as_of=AS_OF)
    assert j["summary"]["events_matched"] == 3
    assert j["evidence"]["efts_requests"] == 2


# --------------------------------------------------------------------------- #
# API: POST /v1/executive-changes (mocked)
# --------------------------------------------------------------------------- #
def test_exec_market_scan(client: TestClient, fake: FakeSources):
    j = _post(client, "/v1/executive-changes", days=7, limit=100, as_of=AS_OF)
    assert j["endpoint"] == "executive_changes"
    assert j["query"]["scope"] == "market"
    assert j["query"]["item_code"] == "5.02"
    assert j["query"]["window_start"] == "2026-12-16"

    s = j["summary"]
    assert s["source_mode"] == "edgar_full_text_search"
    assert s["total_matches"] == 100
    assert s["hits_scanned"] == 100
    assert s["events_matched"] == 100
    assert s["events_returned"] == 100
    assert s["companies_affected"] == 97  # three companies filed twice (8-K + 8-K/A) in the window
    assert s["max_event_severity_score"] == 100  # multi-item 8-K (5.01 + 2.01 + 5.02 + 3.03 + 5.03 …) caps at 100
    assert s["alert_level"] == "critical"
    assert all("5.02" in e["item_codes"] for e in j["events"])

    top = next(e for e in j["events"] if e["event_severity_score"] == 100)
    assert top["primary_category"] == "change_of_control"
    assert "5.01" in top["item_codes"]
    assert top["score_breakdown"]["score_capped"] is True
    assert top["alert_level"] == "critical"

    # 1.01 (65) + 5.02 (62) compounds to 65 + 0.15*62 = 74.3 -> 74
    compound = next(e for e in j["events"] if e["item_codes"] == ["1.01", "5.02", "9.01"])
    assert compound["event_severity_score"] == 74
    assert compound["alert_level"] == "high"
    assert compound["score_breakdown"]["secondary_item_codes"] == ["5.02"]

    plain = next(e for e in j["events"] if e["item_codes"] == ["5.02"])
    assert plain["event_severity_score"] == 62
    assert plain["alert_level"] == "high"
    assert plain["primary_category"] == "leadership_change"

    ev = j["evidence"]
    assert ev["sources_checked"] == ["sec_edgar_full_text_search"]
    assert ev["efts_query"] == '"Item 5.02"'
    assert ev["efts_requests"] == 1
    assert ev["efts_pages_scanned"] == 1
    assert "Item 5.02" in j["summary"]["summary_signals"][0]


def test_exec_market_sort_severity_and_amendments(client: TestClient):
    j = _post(client, "/v1/executive-changes", days=7, sort="severity_desc", limit=5, as_of=AS_OF)
    scores = [e["event_severity_score"] for e in j["events"]]
    assert scores == sorted(scores, reverse=True)
    assert scores[0] == 100

    j2 = _post(client, "/v1/executive-changes", days=7, include_amendments=False, limit=100, as_of=AS_OF)
    assert j2["summary"]["events_matched"] == 90  # 10 of the 100 hits are 8-K/A
    assert all(e["is_amendment"] is False for e in j2["events"])


def test_exec_company_aapl(client: TestClient):
    j = _post(client, "/v1/executive-changes", ticker="AAPL", days=730, as_of=AS_OF)
    assert j["query"]["scope"] == "company"
    assert j["company"]["cik"] == "0000320193"
    s = j["summary"]
    assert s["source_mode"] == "company_filings"
    assert s["events_matched"] == 7
    assert s["companies_affected"] == 1
    assert s["max_event_severity_score"] == 62
    assert s["alert_level"] == "high"
    assert all(e["item_codes"] == ["5.02"] for e in j["events"])
    assert all(e["event_severity_score"] == 62 for e in j["events"])
    assert all(e["primary_category"] == "leadership_change" for e in j["events"])
    assert all(e["cik"] == "0000320193" and e["ticker"] == "AAPL" for e in j["events"])
    assert j["events"][0]["filing_date"] == "2026-09-01"
    assert j["evidence"]["sources_checked"] == ["sec_edgar_submissions"]
    assert j["evidence"]["tickers_requests"] == 1


def test_exec_validation_errors(client: TestClient, fake: FakeSources):
    assert client.post("/v1/executive-changes", json={"days": 0}).status_code == 422
    assert client.post("/v1/executive-changes", json={"days": 731}).status_code == 422
    assert client.post("/v1/executive-changes", json={"limit": 0}).status_code == 422
    assert client.post("/v1/executive-changes", json={"sort": "weird"}).status_code == 422
    assert fake.calls == []


# --------------------------------------------------------------------------- #
# Proxy secret guard
# --------------------------------------------------------------------------- #
def test_proxy_secret_guard(client: TestClient, monkeypatch):
    monkeypatch.setenv("RAPIDAPI_PROXY_SECRET", "s3cret-value")
    company_body = {"ticker": "AAPL", "days": 730, "limit": 1, "as_of": AS_OF}
    cyber_body = {"days": 90, "limit": 1, "as_of": AS_OF}
    exec_body = {"ticker": "AAPL", "days": 730, "limit": 1, "as_of": AS_OF}

    assert client.post("/v1/company-events", json=company_body).status_code == 401
    assert client.post("/v1/cyber-incidents", json=cyber_body).status_code == 401
    assert client.post("/v1/executive-changes", json=exec_body).status_code == 401

    headers = {"X-RapidAPI-Proxy-Secret": "s3cret-value"}
    assert client.post("/v1/company-events", json=company_body, headers=headers).status_code == 200
    assert client.post("/v1/cyber-incidents", json=cyber_body, headers=headers).status_code == 200
    assert client.post("/v1/executive-changes", json=exec_body, headers=headers).status_code == 200
    assert client.get("/health").status_code == 200  # health is always open


# --------------------------------------------------------------------------- #
# Live smoke tests (real SEC EDGAR endpoints, fixed as_of for stability)
# --------------------------------------------------------------------------- #
@pytest.mark.live
def test_live_health_and_index():
    with TestClient(app) as c:
        h = c.get("/health").json()
        assert h["status"] == "ok"
        idx = c.get("/").json()
        assert "POST /v1/company-events" in idx["endpoints"]


@pytest.mark.live
def test_live_company_events_aapl():
    with TestClient(app) as c:
        r = c.post(
            "/v1/company-events",
            json={"ticker": "AAPL", "days": 730, "limit": 10, "as_of": AS_OF},
        )
        assert r.status_code == 200, r.text
        j = r.json()
        assert j["evidence"]["sources_failed"] == []
        assert j["evidence"]["partial"] is False
        assert j["company"]["cik"] == "0000320193"
        assert "Apple" in j["company"]["name"]
        assert j["company"]["ticker"] == "AAPL"
        assert j["summary"]["8k_filings_matched"] >= 10
        assert j["summary"]["non_routine_event_count"] >= 5
        assert j["summary"]["max_event_severity_score"] >= 50
        assert j["summary"]["company_risk_score"] >= 50
        assert j["events"], "expected 8-K events"
        assert len(j["events"]) <= 10
        dates = [e["filing_date"] for e in j["events"]]
        assert dates == sorted(dates, reverse=True)
        assert all("2024-12-23" <= d <= AS_OF for d in dates)
        exec_events = [e for e in j["events"] if "5.02" in e["item_codes"]]
        assert exec_events, "expected at least one Item 5.02 filing for Apple"
        assert all(e["event_severity_score"] >= 62 for e in exec_events)
        assert all(e["filing_url"] and "sec.gov/Archives/edgar/data/320193" in e["filing_url"] for e in j["events"])
        assert all(e["summary_signals"] or e["data_quality"] == "items_missing" for e in j["events"])
        assert j["scoring_model"]["accumulation_factor_event"] == 0.15


@pytest.mark.live
def test_live_company_events_unfi_cyber():
    with TestClient(app) as c:
        r = c.post(
            "/v1/company-events",
            json={"cik": "1020859", "days": 1825, "item_codes": ["1.05"], "as_of": AS_OF},
        )
        assert r.status_code == 200, r.text
        j = r.json()
        assert j["evidence"]["sources_failed"] == []
        assert j["company"]["cik"] == "0001020859"
        assert j["company"]["ticker"] == "UNFI"
        assert j["summary"]["8k_filings_matched"] >= 1
        assert all("1.05" in e["item_codes"] for e in j["events"])
        ev = j["events"][0]
        assert ev["primary_category"] == "cyber_incident"
        assert ev["event_severity_score"] >= 92
        assert ev["alert_level"] == "critical"
        assert ev["filing_url"].startswith("https://www.sec.gov/Archives/edgar/data/1020859/")
        assert j["summary"]["company_risk_score"] >= 92


@pytest.mark.live
def test_live_cyber_market():
    with TestClient(app) as c:
        r = c.post("/v1/cyber-incidents", json={"days": 90, "limit": 25, "as_of": AS_OF})
        assert r.status_code == 200, r.text
        j = r.json()
        assert j["evidence"]["sources_failed"] == []
        assert j["evidence"]["partial"] is False
        assert j["query"]["scope"] == "market"
        assert j["summary"]["events_matched"] >= 1
        assert j["summary"]["companies_affected"] >= 1
        assert j["summary"]["max_event_severity_score"] == 92
        assert j["summary"]["alert_level"] == "critical"
        assert all("1.05" in e["item_codes"] for e in j["events"])
        assert all(e["event_severity_score"] == 92 and e["alert_level"] == "critical" for e in j["events"])
        assert all(e["cik"] and e["company_name"] for e in j["events"])
        assert all(e["filing_url"] for e in j["events"])
        assert all("2026-09-24" <= e["filing_date"] <= AS_OF for e in j["events"])


@pytest.mark.live
def test_live_cyber_company_unfi():
    with TestClient(app) as c:
        r = c.post("/v1/cyber-incidents", json={"ticker": "UNFI", "days": 730, "as_of": AS_OF})
        assert r.status_code == 200, r.text
        j = r.json()
        assert j["evidence"]["sources_failed"] == []
        assert j["query"]["scope"] == "company"
        assert j["summary"]["events_matched"] >= 1
        assert all("1.05" in e["item_codes"] for e in j["events"])
        assert all(e["event_severity_score"] >= 92 for e in j["events"])
        assert j["company"]["cik"] == "0001020859"


@pytest.mark.live
def test_live_exec_market():
    with TestClient(app) as c:
        r = c.post("/v1/executive-changes", json={"days": 7, "limit": 10, "as_of": AS_OF})
        assert r.status_code == 200, r.text
        j = r.json()
        assert j["evidence"]["sources_failed"] == []
        assert j["query"]["scope"] == "market"
        assert j["summary"]["events_matched"] >= 1
        assert j["summary"]["companies_affected"] >= 1
        assert j["evidence"]["efts_total_matches"] >= j["summary"]["events_matched"]
        assert all("5.02" in e["item_codes"] for e in j["events"])
        assert all(e["event_severity_score"] >= 62 for e in j["events"])
        assert all("2026-12-16" <= e["filing_date"] <= AS_OF for e in j["events"])
        assert all(e["cik"] and e["company_name"] for e in j["events"])


@pytest.mark.live
def test_live_exec_company_aapl():
    with TestClient(app) as c:
        r = c.post("/v1/executive-changes", json={"ticker": "AAPL", "days": 730, "as_of": AS_OF})
        assert r.status_code == 200, r.text
        j = r.json()
        assert j["evidence"]["sources_failed"] == []
        assert j["summary"]["events_matched"] >= 5
        assert all(e["item_codes"] == ["5.02"] for e in j["events"])
        assert all(e["event_severity_score"] == 62 for e in j["events"])


@pytest.mark.live
def test_live_validation_errors():
    with TestClient(app) as c:
        assert c.post("/v1/company-events", json={}).status_code == 422
        assert c.post("/v1/company-events", json={"ticker": "ZZZZZ"}).status_code == 422
        assert c.post("/v1/cyber-incidents", json={"days": 9999}).status_code == 422
        assert c.post("/v1/executive-changes", json={"cik": "not-a-cik"}).status_code == 422
