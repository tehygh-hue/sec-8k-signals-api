# SEC EDGAR 8-K Material Event & Risk Signal API

FastAPI service that turns U.S. public companies' **Form 8-K** filings (official SEC EDGAR data, no API key) into scored, agent-ready risk signals: **`event_severity_score` (0–100)**, **`alert_level`**, **event category**, **`summary_signals`**, and a **`company_risk_score`** roll-up.

Part of the Track 3 high-value B2B API line (`monetization_2500/rapidapi-06-sec-8k-signals`). Built to be listed on **API.market / RapidAPI / Zyla** with an auto-generated **MCP endpoint** (stable `operationId`s in OpenAPI 3.1).

## Live deployment & status (2026-12-25)

| Item | Value |
| --- | --- |
| Base URL | https://sec-8k-signals-api.onrender.com |
| Health check | https://sec-8k-signals-api.onrender.com/health — HTTP 200 `{"status":"ok", ...}` (verified 2026-12-25) |
| Docs / OpenAPI | https://sec-8k-signals-api.onrender.com/docs · https://sec-8k-signals-api.onrender.com/openapi.json (repo `docs/openapi.json` is canonical — updated 2026-12-25; reflected in live `/openapi.json` after the next Render deploy) |
| API.market listing | https://api.market/store/workflowrefugee/sec-8k-signals — **In Review** (re-submitted 2026-12-24; store preview returns 404 until approved) |
| MCP endpoint | https://prod.api.market/api/mcp/workflowrefugee/sec-8k-signals — activates after API.market approval |
| Catalog / hub | https://tehygh-hue.github.io/b2b-api-mcp-hub/#sec-8k-signals |

### Quick start (live)

```bash
curl -X POST "https://sec-8k-signals-api.onrender.com/v1/company-events" \
  -H "Content-Type: application/json" \
  -d '{"ticker": "AAPL", "days": 730, "limit": 10}'
```

Direct calls to the Render URL above need no auth header (verified 2026-12-25). Through the API.market gateway, add the auth header shown in the API.market dashboard.

### Pricing (API.market, 2026-12-24)

| Plan | Price | Quota | Limit | Notes |
| --- | --- | --- | --- | --- |
| **Free trial** | $0 | 50 calls / 7 days | HARD — no overage calls | Evaluation, all 5 endpoints |
| **Pro** | $19 / mo | 1,000 calls / mo | HARD | Researchers / analysts tracking a watchlist of companies |
| **Ultra** | $49 / mo | 5,000 calls / mo | HARD | High-volume market-wide monitoring and agent pipelines |

The RapidAPI draft (`RAPIDAPI_LISTING.md`) keeps a separate ladder: Free 20/mo · Pro $19/mo 1,000 · Ultra $49/mo 5,000 (not submitted yet).

## Endpoints

| Method | Path | operationId (MCP tool name) | Purpose |
| --- | --- | --- | --- |
| GET | `/health` | `health_check` | Liveness probe |
| GET | `/` | `service_index` | Service metadata, endpoint list, scoring model (full 8-K item base-score table) |
| POST | `/v1/company-events` | `company_8k_events` | Scored Form 8-K events for one company (`ticker` or `cik`) in a look-back window |
| POST | `/v1/cyber-incidents` | `cyber_incident_8k_events` | Item 1.05 material cybersecurity incidents — one company or market-wide |
| POST | `/v1/executive-changes` | `executive_change_8k_events` | Item 5.02 director/officer changes — one company or market-wide |
| GET | `/openapi.json` | — | OpenAPI 3.1 schema (static copy: `docs/openapi.json`) |
| GET | `/docs` | — | Swagger UI |

All business endpoints are plain JSON `POST`s. Every response uses one envelope:
`api_version`, `service`, `endpoint`, `request_id`, `generated_at`, then the payload (`query`, `company`, `summary`, `events`, `scoring_model`, `evidence`, `disclaimer`).

## Data sources (official SEC EDGAR, keyless)

| Source | Endpoint | Use |
| --- | --- | --- |
| Submissions JSON | `https://data.sec.gov/submissions/CIK##########.json` | Company profile + `filings.recent` (latest ~1,000 filings; 8-K rows include EDGAR's structured `items` field, e.g. `"1.05,9.01"`) |
| Company tickers | `https://www.sec.gov/files/company_tickers.json` | Ticker → CIK resolution (`AAPL`, `BRK-B`, …), cached 24 h |
| EDGAR full-text search | `https://efts.sec.gov/LATEST/search-index` | Market-wide scans (`q="Item 1.05"` / `"Item 5.02"`, `forms=8-K`, custom date range), then filtered to hits whose structured `items` contains the target code |

Every request sends a declarative **`User-Agent`** header per the SEC Internet Security Policy / fair-access policy (set `SEC_EDGAR_USER_AGENT` to your own agent name + contact email). Requests are sequential and cached in-process (SUBMISSIONS 5 min, TICKERS 24 h, EFTS 5 min) — well under the SEC's 10 requests/second limit. Nothing is stored.

## Scoring model (v1.0)

```
event_severity_score = min(100, round(
    top_item_base_score
    + 0.15 * sum(base_score of other non-routine items with base_score >= 40)
))

company_risk_score = min(100, round(
    top non-routine event score
    + min(10, 2 * count(other non-routine event scores >= 50))
))            # 0 when the company has no non-routine 8-K in the window

alert_level:  critical 80–100 · high 60–79 · medium 40–59 · low 20–39 · info 0–19
```

Routine items (`2.02` earnings, `5.07` shareholder votes, `6.01`/`6.05` ABS disclosures, `7.01` Reg FD, `8.01` other events, `9.01` exhibits) are scored individually but **never compound** an event score and **never contribute** to `company_risk_score`, so quarterly earnings alone do not flag a company.

### Form 8-K item base scores

| Item | Event | Category | Base | Routine |
| --- | --- | --- | --- | --- |
| 1.03 | Bankruptcy or receivership | `bankruptcy` | 100 | |
| 1.05 | Material cybersecurity incident | `cyber_incident` | 92 | |
| 4.02 | Non-reliance on prior financials (restatement) | `restatement` | 90 | |
| 2.06 | Material impairment | `impairment` | 85 | |
| 5.01 | Change in control | `change_of_control` | 82 | |
| 3.01 | Delisting / listing-standard failure | `delisting` | 80 | |
| 2.04 | Debt acceleration / trigger event | `debt_acceleration` | 78 | |
| 4.01 | Change in certifying accountant | `auditor_change` | 74 | |
| 1.02 | Termination of a material agreement | `agreement_termination` | 72 | |
| 2.01 | Completed acquisition or disposition | `acquisition_disposition` | 70 | |
| 2.05 | Exit or disposal costs | `exit_costs` | 68 | |
| 1.01 | Entry into a material agreement | `material_agreement` | 65 | |
| 5.02 | Director/officer departure, election or appointment | `leadership_change` | 62 | |
| 6.04 | Failure to make a required distribution (ABS) | `abs_event` | 62 | |
| 1.04 | Mine safety shutdown / violation | `mine_safety` | 58 | |
| 3.03 | Material modification to security-holder rights | `shareholder_rights` | 58 | |
| 2.03 | New direct financial obligation | `financing` | 55 | |
| 5.04 | Temporary benefit-plan trading suspension | `benefit_plan_suspension` | 50 | |
| 2.02 | Results of operations (earnings) | `earnings` | 50 | routine |
| 5.03 | Bylaws/articles/fiscal-year amendment | `bylaws_change` | 45 | |
| 5.06 | Change in shell-company status | `shell_status` | 40 | |
| 3.02 | Unregistered equity sale | `equity_sale` | 35 | |
| 6.02 / 6.03 | ABS servicer/trustee or credit-enhancement change | `abs_event` | 35 | |
| 5.05 | Code of ethics amendment / waiver | `ethics_change` | 30 | |
| 7.01 | Regulation FD disclosure | `regulation_fd` | 25 | routine |
| 8.01 | Other events | `other_events` | 25 | routine |
| 5.07 | Shareholder vote results | `shareholder_vote` | 20 | routine |
| 6.01 / 6.05 | ABS disclosures | `abs_event` | 15 | routine |
| 9.01 | Financial statements and exhibits | `exhibits` | 5 | routine |

Unknown item codes get base 35 (`other`); filings with an empty EDGAR `items` field get score 0, `alert_level: info`, `data_quality: items_missing`.

## Request parameters

### `POST /v1/company-events`

| Field | Type | Default | Notes |
| --- | --- | --- | --- |
| `ticker` | string | — | SEC ticker (case-insensitive; `BRK.B` → `BRK-B` alias accepted). Required unless `cik` is given |
| `cik` | string | — | 1–10 digits (optionally `CIK…` prefix), zero-padded internally. Required unless `ticker` is given |
| `days` | int | 365 | Look-back window ending on `as_of` (1–1825) |
| `item_codes` | string[] \| string | — | Keep filings containing ANY of these item codes (e.g. `["1.05","5.02"]` or `"1.05,5.02"`) |
| `min_severity_score` | int | 0 | Keep events with `event_severity_score >=` this value (0–100) |
| `include_routine` | bool | true | false = non-routine events only |
| `include_amendments` | bool | true | Include Form 8-K/A |
| `sort` | string | `date_desc` | `date_desc` or `severity_desc` |
| `limit` | int | 25 | 1–100 (summary always covers all matched events) |
| `as_of` | date | today UTC | End of the look-back window (YYYY-MM-DD) — reproducible backtests |

### `POST /v1/cyber-incidents` (Item 1.05)

Optional `ticker` or `cik` narrows the scan to one company's submissions JSON; omitting both runs a market-wide EDGAR full-text scan. Fields: `days` (default 90, 1–730), `min_severity_score`, `include_amendments`, `sort`, `limit` (1–100), `as_of`.

### `POST /v1/executive-changes` (Item 5.02)

Same shape as `/v1/cyber-incidents` with `days` default 14 (1–730).

## Response highlights

Per event:

- `accession_number`, `form` (`8-K` / `8-K/A`), `is_amendment`, `filing_date`, `report_date`, `acceptance_datetime`
- `items_raw`, `item_codes`, `item_details[]` (`code`, `label`, `category`, `base_score`, `routine`)
- `event_severity_score` (0–100), `alert_level`, `primary_category`, `categories[]`
- `is_routine`, `data_quality`, `summary_signals[]`
- `score_breakdown` (`top_item_code`, `top_item_score`, `secondary_item_codes`, `secondary_points`, `raw_total`, `final_score`, `score_capped`)
- `filing_url` (`https://www.sec.gov/Archives/edgar/data/{cik}/{accession}-index.htm`), `document_url` (primary document), `primary_document`

Company-level `summary` (`/v1/company-events`):

- `8k_filings_matched`, `non_routine_event_count`, `routine_event_count`, `material_event_count`
- `max_event_severity_score`, `max_event_alert_level`
- `company_risk_score`, `alert_level`, `company_risk_breakdown`
- `category_counts`, `item_counts`, `latest_material_event`, `summary_signals[]`, `events_returned`, `events_truncated`

Market/company `summary` (`/v1/cyber-incidents`, `/v1/executive-changes`):

- `source_mode` (`edgar_full_text_search` | `company_filings`), `total_matches`, `hits_scanned`, `search_truncated`, `pages_scanned`
- `events_matched`, `events_returned`, `events_truncated`, `companies_affected`
- `max_event_severity_score`, `alert_level`, `top_companies[]` (top 10), `summary_signals[]`

`evidence` reports the sources checked, request counters, window (`as_of`, `window_start`, `window_end`) and scope facts (`8k_filings_in_scope`, `oldest_filing_date_in_scope`, `window_covers_scope`; or `efts_total_matches`, `efts_hits_scanned`, `efts_pages_scanned`, `search_truncated`).

## Quick start

```bash
cd monetization_2500/rapidapi-06-sec-8k-signals
python3 -m pip install -r requirements-dev.txt

# tests (46 mocked + 8 live SEC smoke)
python3 -m pytest -q
python3 -m pytest -q -m "not live"      # offline (mocked)

# run locally
uvicorn app.main:app --reload --port 8000
curl -s http://127.0.0.1:8000/health

curl -s -X POST http://127.0.0.1:8000/v1/company-events \
  -H 'Content-Type: application/json' \
  -d '{"ticker": "AAPL", "days": 730, "limit": 5}'

curl -s -X POST http://127.0.0.1:8000/v1/cyber-incidents \
  -H 'Content-Type: application/json' \
  -d '{"days": 90, "limit": 10}'

curl -s -X POST http://127.0.0.1:8000/v1/executive-changes \
  -H 'Content-Type: application/json' \
  -d '{"days": 7, "limit": 5}'

# regenerate docs/openapi.json + docs/SAMPLE_OUTPUT.md from live SEC EDGAR
python3 scripts/build_docs.py
```

## Environment variables

| Variable | Default | Purpose |
| --- | --- | --- |
| `SEC_EDGAR_USER_AGENT` | `sec-8k-signal-api/1.0 (tehygh@gmail.com)` | Declarative User-Agent sent to SEC EDGAR — set your own name + contact email before going live |
| `RAPIDAPI_PROXY_SECRET` | unset | When set, business endpoints require the matching `X-RapidAPI-Proxy-Secret` header (401 otherwise); `/health` stays open |
| `SUBMISSIONS_CACHE_TTL_SECONDS` | 300 | In-process cache for submissions JSON per CIK |
| `TICKERS_CACHE_TTL_SECONDS` | 86400 | Cache for company_tickers.json |
| `EFTS_CACHE_TTL_SECONDS` | 300 | Cache for EDGAR full-text search pages |

## Deploy (Render free / Docker)

- `render.yaml` included: service `sec-8k-signal-api`, Python 3.12, health check `/health`, `RAPIDAPI_PROXY_SECRET` sync:false.
- `Dockerfile` included (`uvicorn app.main:app --host 0.0.0.0 --port $PORT`).
- After deploy: confirm `GET /health`, then import `docs/openapi.json` (or the deployed `/openapi.json`) into API.market / RapidAPI / Zyla. See `API_MARKET_LISTING.md` and `RAPIDAPI_LISTING.md` for copy-paste listing text and the full publish checklist.

## Honest limits

- Scoring uses **Form 8-K item metadata only** (item codes, form type, filing/report dates) — it does not parse the narrative filing text. It cannot tell a CEO resignation from a routine director appointment inside Item 5.02, or quantify a breach inside Item 1.05. Always verify against the linked SEC filing.
- `filings.recent` covers the latest ~1,000 filings per CIK (typically 5–10+ years); `evidence.window_covers_scope` tells you whether the requested window predates the scope.
- Market-wide scans use EDGAR full-text search (relevance-ranked, max 100 hits per page, capped at 5 pages = 500 scanned hits per call; see `evidence.search_truncated`), then filter to structured `items` containing the target code. For dense windows (e.g. Item 5.02 over 30+ days) narrow `days` or scope by ticker/CIK.
- EDGAR full-text search occasionally returns transient HTTP 500s; the client retries twice before returning 503.
- Informational signal only — not investment, legal or accounting advice. Not affiliated with or endorsed by the U.S. Securities and Exchange Commission.

## Project layout

```
app/main.py        FastAPI app, 5 routes, optional proxy-secret guard, error mapping
app/scoring.py     8-K item catalog, event scoring, company roll-up, item scans
app/schemas.py     Pydantic v2 request models with examples
app/sources.py     SEC EDGAR client (submissions, tickers, FTS) + TTL cache
scripts/build_docs.py  Regenerate docs/openapi.json + docs/SAMPLE_OUTPUT.md
tests/test_api.py  46 mocked + 8 live tests
tests/fixtures/    Trimmed live SEC captures (submissions, tickers, FTS)
docs/openapi.json  Static OpenAPI 3.1 (stable operationIds)
docs/SAMPLE_OUTPUT.md  Real live responses for every endpoint
API_MARKET_LISTING.md / RAPIDAPI_LISTING.md  Listing copy + publish checklist
render.yaml / Dockerfile / requirements*.txt
```
