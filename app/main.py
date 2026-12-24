"""SEC EDGAR 8-K Material Event & Risk Signal API — FastAPI entry point.

API.market / RapidAPI / Zyla ready: every business endpoint is a plain JSON POST
and the OpenAPI 3.1 schema is served at /openapi.json (a static copy lives in
docs/openapi.json with stable operationIds that become MCP tool names).
"""

from __future__ import annotations

import os
import uuid
from datetime import datetime, timezone
from typing import Any, Iterator

import httpx
from fastapi import Body, Depends, FastAPI, HTTPException, Request

from . import API_NAME, __version__
from .schemas import CompanyEventsRequest, CyberIncidentsRequest, ExecutiveChangesRequest
from .scoring import (
    ALERT_LEVELS,
    COMPANY_REPEAT_BONUS,
    COMPANY_REPEAT_BONUS_CAP,
    EVENT_ACCUMULATION_FACTOR,
    ITEM_CATALOG,
    MATERIAL_EVENT_MIN_SCORE,
    ROUTINE_ITEM_CODES,
    InputError,
    company_events_core,
    cyber_incidents_core,
    executive_changes_core,
)
from .sources import USER_AGENT, SourceClient, SourceError, UpstreamInputError

SOURCES = ["sec_edgar_submissions", "sec_edgar_full_text_search", "sec_edgar_company_tickers"]

DESCRIPTION = """
**Turn any U.S. public company's Form 8-K filings into a scored, agent-ready risk signal.**

SEC EDGAR 8-K Material Event & Risk Signal API reads official, free, keyless **SEC EDGAR** data —
the **submissions JSON** (`data.sec.gov/submissions/CIK##########.json`, including EDGAR's structured
Form 8-K `items` field such as `"1.05,9.01"`), the **company ticker → CIK map**
(`www.sec.gov/files/company_tickers.json`) and **EDGAR full-text search**
(`efts.sec.gov/LATEST/search-index`) — and turns Form 8-K filings into one normalized JSON response.

### What you get

- **`event_severity_score` (0–100)** + **`alert_level`** (`critical` / `high` / `medium` / `low` / `info`)
  with an auditable `score_breakdown`:
  `event_severity_score = min(100, round(top_item_base_score + 0.15 × sum(other non-routine item base scores ≥ 40)))`
- **`primary_category`** + **`categories`** — `cyber_incident`, `leadership_change`, `restatement`,
  `bankruptcy`, `material_agreement`, `agreement_termination`, `impairment`, `delisting`,
  `auditor_change`, `change_of_control`, `debt_acceleration`, `acquisition_disposition`, `earnings`, …
- **`summary_signals`** — plain-language signals an AI agent or research bot can branch on
  (e.g. `"Item 1.05 — Material cybersecurity incident disclosed — assess breach scope…"`).
- **`company_risk_score` (0–100)** — company-level roll-up over the window
  (`top non-routine event + min(10, 2 × count(other non-routine events ≥ 50))`; routine earnings/exhibit
  filings never contribute), plus `category_counts`, `item_counts` and `latest_material_event`.
- **Official SEC filing links** (`filing_url`, `document_url`) for every event.
- **`evidence`** — data source, window (`as_of`, `window_start`), request counts, EDGAR search totals.

### Endpoints

| Method | Path | operationId (MCP tool name) | Purpose |
| --- | --- | --- | --- |
| GET | `/health` | `health_check` | Liveness probe |
| GET | `/` | `service_index` | Service metadata + scoring model + endpoint list |
| POST | `/v1/company-events` | `company_8k_events` | All Form 8-K events for one company (ticker or CIK) in a window, scored |
| POST | `/v1/cyber-incidents` | `cyber_incident_8k_events` | Item 1.05 material cybersecurity incidents — one company or market-wide |
| POST | `/v1/executive-changes` | `executive_change_8k_events` | Item 5.02 officer/director changes — one company or market-wide |

### Form 8-K items covered (scored 0–100)

| Item | Event | Base score |
| --- | --- | --- |
| 1.03 | Bankruptcy or receivership | 100 |
| 1.05 | Material cybersecurity incident | 92 |
| 4.02 | Non-reliance on prior financials (restatement) | 90 |
| 2.06 | Material impairment | 85 |
| 5.01 | Change in control | 82 |
| 3.01 | Delisting / listing-standard failure | 80 |
| 2.04 | Debt acceleration / trigger event | 78 |
| 4.01 | Change in certifying accountant | 74 |
| 1.02 | Termination of a material agreement | 72 |
| 2.01 | Completed acquisition or disposition | 70 |
| 2.05 | Exit or disposal costs | 68 |
| 1.01 | Entry into a material agreement | 65 |
| 5.02 | Director/officer departure, election or appointment | 62 |
| 6.04 | Failure to make a required distribution (ABS) | 62 |
| 1.04 | Mine safety shutdown / violation | 58 |
| 3.03 | Material modification to security-holder rights | 58 |
| 2.03 | New direct financial obligation | 55 |
| 5.04 | Temporary benefit-plan trading suspension | 50 |
| 2.02 | Results of operations (earnings) — routine | 50 |
| 5.03 | Bylaws/articles/fiscal-year amendment | 45 |
| 5.06 | Change in shell-company status | 40 |
| 3.02 | Unregistered equity sale | 35 |
| 6.02 / 6.03 | ABS servicer/trustee or credit-enhancement change | 35 |
| 5.05 | Code of ethics amendment / waiver | 30 |
| 7.01 | Regulation FD disclosure — routine | 25 |
| 8.01 | Other events — routine | 25 |
| 5.07 | Shareholder vote results — routine | 20 |
| 6.01 / 6.05 | ABS disclosures — routine | 15 |
| 9.01 | Financial statements and exhibits — routine | 5 |

Routine items (`2.02`, `5.07`, `6.01`, `6.05`, `7.01`, `8.01`, `9.01`) are scored individually but never
compound an event score and never contribute to `company_risk_score`.

### Sources and compliance

- SEC EDGAR public JSON endpoints (no API key, no login). Every request sends a declarative
  `User-Agent` header (`SEC_EDGAR_USER_AGENT` env var; set it to your own agent + contact email) per the
  SEC Internet Security Policy and fair-access rate limits (well under 10 requests/second).
- Stateless: nothing is stored between calls. Responses are cached in-process for a short TTL.
- **Honest limits:** scoring uses Form 8-K item metadata (codes, dates, form type) only — it does not
  parse the narrative filing text, so it cannot tell a CEO resignation from a routine director
  appointment inside Item 5.02, or quantify a breach inside Item 1.05. Market-wide scans use EDGAR
  full-text search (top relevance-ranked hits, up to 500 scanned per call; see `evidence.search_truncated`).
  `filings.recent` covers the latest ~1,000 filings per company (typically 5–10+ years).
- Informational signal only — not investment, legal or accounting advice. Independent tool, not
  affiliated with or endorsed by the SEC.
"""

from .openapi_examples import RESPONSE_EXAMPLES


app = FastAPI(
    title="SEC EDGAR 8-K Material Event & Risk Signal API",
    version=__version__,
    description=DESCRIPTION,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    contact={"name": "SEC EDGAR 8-K Material Event & Risk Signal API"},
    license_info={"name": "Commercial API - API.market listing"},
    servers=[{"url": "/", "description": "Current host (API.market gateway or direct deployment)"}],
    openapi_tags=[
        {"name": "health", "description": "Liveness and service info"},
        {"name": "company-events", "description": "Scored Form 8-K events for one company (ticker or CIK)"},
        {"name": "cyber-incidents", "description": "Item 1.05 material cybersecurity incident 8-K filings"},
        {"name": "executive-changes", "description": "Item 5.02 officer/director change 8-K filings"},
    ],
)

def _install_openapi_examples(application: FastAPI) -> None:
    """Attach media-type-level 200 response examples (trimmed real live responses, 2026-12-25)."""
    base_openapi = application.openapi

    def custom_openapi():
        if application.openapi_schema:
            return application.openapi_schema
        schema = base_openapi()
        paths = schema.get("paths", {})
        for key, example in RESPONSE_EXAMPLES.items():
            method, _, path = key.partition(" ")
            operation = (paths.get(path) or {}).get(method.lower())
            if operation is None:
                continue
            responses = operation.setdefault("responses", {})
            content = responses.setdefault("200", {}).setdefault("content", {}).setdefault("application/json", {})
            content.setdefault("example", example)
        return schema

    application.openapi = custom_openapi


_install_openapi_examples(app)



def verify_proxy_secret(request: Request) -> None:
    """Optional RapidAPI gateway check.

    When ``RAPIDAPI_PROXY_SECRET`` is set in the environment, requests must carry the matching
    ``X-RapidAPI-Proxy-Secret`` header (RapidAPI sends this automatically for secret-protected APIs).
    When the variable is unset the check is disabled. The header is read from the raw
    request so it does not appear as an input parameter in the public OpenAPI schema.
    """
    expected = os.environ.get("RAPIDAPI_PROXY_SECRET")
    if not expected:
        return
    supplied = request.headers.get("X-RapidAPI-Proxy-Secret")
    if not supplied or supplied != expected:
        raise HTTPException(status_code=401, detail="Invalid or missing X-RapidAPI-Proxy-Secret header.")


def get_source_client() -> Iterator[SourceClient]:
    """FastAPI dependency: an httpx-backed SEC EDGAR client scoped to one request.

    Tests override this dependency with an ``httpx.MockTransport`` client.
    """
    timeout = httpx.Timeout(25.0, connect=8.0)
    with httpx.Client(
        timeout=timeout,
        headers={"User-Agent": USER_AGENT, "Accept": "application/json"},
        follow_redirects=True,
    ) as http:
        yield SourceClient(http)


def _envelope(endpoint: str, payload: dict[str, Any]) -> dict[str, Any]:
    return {
        "api_version": __version__,
        "service": API_NAME,
        "endpoint": endpoint,
        "request_id": uuid.uuid4().hex[:12],
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z"),
        **payload,
    }


def _handle_errors(fn, *args, **kwargs) -> dict[str, Any]:
    try:
        return fn(*args, **kwargs)
    except (InputError, UpstreamInputError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except SourceError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@app.get(
    "/",
    tags=["health"],
    summary="Service index",
    operation_id="service_index",
    description="Service metadata, version, endpoint list, Form 8-K item base-score table and scoring model.",
)
def root() -> dict[str, Any]:
    return {
        "service": API_NAME,
        "name": "SEC EDGAR 8-K Material Event & Risk Signal API",
        "version": __version__,
        "description": (
            "Scored Form 8-K material-event signals (item-code severity score, event category, alert_level, "
            "summary_signals, company risk roll-up) from official SEC EDGAR data for research bots and AI agents."
        ),
        "docs": "/docs",
        "openapi": "/openapi.json",
        "endpoints": [
            "GET /health",
            "POST /v1/company-events",
            "POST /v1/cyber-incidents",
            "POST /v1/executive-changes",
        ],
        "sources": SOURCES,
        "scoring": {
            "event_severity_score": (
                "min(100, round(top_item_base_score + 0.15 * sum(other non-routine item base scores >= 40)))"
            ),
            "company_risk_score": (
                "min(100, round(top non-routine event score + min(10, 2 * count(other non-routine events >= 50))))"
            ),
            "alert_levels": {"critical": "80-100", "high": "60-79", "medium": "40-59", "low": "20-39", "info": "0-19"},
            "routine_item_codes": sorted(ROUTINE_ITEM_CODES),
            "item_base_scores": {
                code: {
                    "label": info["label"],
                    "category": info["category"],
                    "base_score": info["base_score"],
                    "routine": info["routine"],
                }
                for code, info in ITEM_CATALOG.items()
            },
        },
        "disclaimer": (
            "Informational signal scoring from SEC EDGAR Form 8-K metadata only — not investment, legal or "
            "accounting advice. Independent tool, not affiliated with or endorsed by the SEC."
        ),
    }


@app.get(
    "/health",
    tags=["health"],
    summary="Health check",
    operation_id="health_check",
    description="Liveness probe. Returns status, service name, version and the SEC EDGAR source list.",
)
def health() -> dict[str, Any]:
    return {
        "status": "ok",
        "service": API_NAME,
        "version": __version__,
        "sources": SOURCES,
    }


@app.post(
    "/v1/company-events",
    tags=["company-events"],
    summary="Scored Form 8-K events for one company (ticker or CIK)",
    operation_id="company_8k_events",
    description=(
        "Resolve a stock `ticker` (SEC company_tickers.json) or `cik` to a company, read its official SEC EDGAR "
        "submissions JSON, and return every Form 8-K / 8-K/A filing in the look-back window with: "
        "`event_severity_score` (0–100) + `alert_level`, `primary_category` + `categories`, `item_codes` + "
        "`item_details`, `summary_signals`, `is_routine`, an auditable `score_breakdown`, and official "
        "`filing_url` / `document_url`. The `summary` rolls the window up into `company_risk_score` (0–100, "
        "non-routine events only), `category_counts`, `item_counts`, `latest_material_event` and "
        "`summary_signals`. Optional `item_codes` filter (e.g. `[\"1.05\"]`), `min_severity_score`, "
        "`include_routine`, `sort` (`date_desc` / `severity_desc`) and `as_of` (reproducible backtest date)."
    ),
    dependencies=[Depends(verify_proxy_secret)],
    response_description="Company profile, scored 8-K event list, company risk summary, scoring model and evidence.",
)
def company_events(
    request: CompanyEventsRequest = Body(...),
    sc: SourceClient = Depends(get_source_client),
) -> dict[str, Any]:
    payload = _handle_errors(
        company_events_core,
        sc,
        ticker=request.ticker,
        cik=request.cik,
        days=request.days,
        item_codes=request.item_codes,
        min_severity_score=request.min_severity_score,
        include_routine=request.include_routine,
        include_amendments=request.include_amendments,
        sort=request.sort,
        limit=request.limit,
        as_of=request.as_of,
    )
    return _envelope("company_events", payload)


@app.post(
    "/v1/cyber-incidents",
    tags=["cyber-incidents"],
    summary="Item 1.05 material cybersecurity incident 8-K filings (company or market-wide)",
    operation_id="cyber_incident_8k_events",
    description=(
        "Find Form 8-K filings disclosing a **material cybersecurity incident (Item 1.05)**. "
        "Pass `ticker` or `cik` to scan one company's submissions JSON, or omit both to run a market-wide "
        "EDGAR full-text search (`q=\"Item 1.05\"`, forms=8-K, custom date range) and return every hit whose "
        "structured item list contains `1.05`, scored with `event_severity_score` (base 92 → `critical`), "
        "`alert_level`, `summary_signals`, company identity (name, ticker, CIK, SIC, location) and official "
        "filing links. Returns `summary` (total EDGAR matches, hits scanned, `companies_affected`, "
        "`top_companies`, `max_event_severity_score`, `alert_level`, `summary_signals`) and `evidence`."
    ),
    dependencies=[Depends(verify_proxy_secret)],
    response_description="Scored Item 1.05 cyber-incident 8-K events, affected companies and summary signals.",
)
def cyber_incidents(
    request: CyberIncidentsRequest = Body(...),
    sc: SourceClient = Depends(get_source_client),
) -> dict[str, Any]:
    payload = _handle_errors(
        cyber_incidents_core,
        sc,
        ticker=request.ticker,
        cik=request.cik,
        days=request.days,
        min_severity_score=request.min_severity_score,
        include_amendments=request.include_amendments,
        sort=request.sort,
        limit=request.limit,
        as_of=request.as_of,
    )
    return _envelope("cyber_incidents", payload)


@app.post(
    "/v1/executive-changes",
    tags=["executive-changes"],
    summary="Item 5.02 officer/director change 8-K filings (company or market-wide)",
    operation_id="executive_change_8k_events",
    description=(
        "Find Form 8-K filings under **Item 5.02** (departure, election or appointment of directors and "
        "certain officers; compensatory arrangements). Pass `ticker` or `cik` to scan one company's "
        "submissions JSON, or omit both to run a market-wide EDGAR full-text search (`q=\"Item 5.02\"`, "
        "forms=8-K, custom date range), filter to hits whose structured item list contains `5.02`, and score "
        "each with `event_severity_score` (base 62 → `high`), `alert_level`, `summary_signals`, company "
        "identity and official filing links. Returns `summary` (total EDGAR matches, hits scanned, "
        "`companies_affected`, `top_companies`, `max_event_severity_score`, `alert_level`, "
        "`summary_signals`) and `evidence` (including `search_truncated` when EDGAR has more hits than the "
        "500-hit scan cap)."
    ),
    dependencies=[Depends(verify_proxy_secret)],
    response_description="Scored Item 5.02 executive-change 8-K events, affected companies and summary signals.",
)
def executive_changes(
    request: ExecutiveChangesRequest = Body(...),
    sc: SourceClient = Depends(get_source_client),
) -> dict[str, Any]:
    payload = _handle_errors(
        executive_changes_core,
        sc,
        ticker=request.ticker,
        cik=request.cik,
        days=request.days,
        min_severity_score=request.min_severity_score,
        include_amendments=request.include_amendments,
        sort=request.sort,
        limit=request.limit,
        as_of=request.as_of,
    )
    return _envelope("executive_changes", payload)
