# API.market Listing — SEC EDGAR 8-K Material Event & Risk Signal API

> Status (2026-12-25): submitted to API.market — **In Review** (re-submitted 2026-12-24). Active plans: **Free trial** $0 · 50 calls / 7 days (HARD) · **Pro** $19/mo · 1,000 · **Ultra** $49/mo · 5,000. Live health: https://sec-8k-signals-api.onrender.com/health · Catalog: https://tehygh-hue.github.io/b2b-api-mcp-hub/#sec-8k-signals

English listing copy for API.market (20% fee, same-day payout, auto-generated MCP endpoint from OpenAPI).

## Listing fields

| Field | Value |
| --- | --- |
| **Name** | SEC EDGAR 8-K Material Event & Risk Signal API |
| **Tagline** | Score any U.S. public company's Form 8-K filings (cyber incidents, executive changes, restatements, material agreements) into an alert-ready 0–100 risk signal — MCP-ready |
| **Category** | Finance / Data (secondary: Business, Developer Tools) |
| **Tags** | sec, edgar, 8-k, form-8k, filings, sec-filings, material-events, risk-signals, cyber-incident, item-1.05, item-5.02, executive-changes, restatement, bankruptcy, earnings, stock-research, financial-data, ai-agent, mcp |
| **OpenAPI spec** | `docs/openapi.json` (OpenAPI 3.1, stable operationIds) |
| **Base URL for listing** | `https://sec-8k-signals-api.onrender.com` |
| **Health check** | `GET /health` |
| **Auth** | API.market managed key (the header API.market shows in your dashboard, e.g. `Authorization: Bearer $API_MARKET_KEY`) |

## Short description (≤ 160 chars)

Score U.S. public companies' SEC Form 8-K filings: item-based 0–100 severity score, alert level, event category, signals.

## Long description

**One call turns a U.S. public company's SEC Form 8-K filings into a scored risk signal an AI agent or research bot can branch on.**

SEC EDGAR 8-K Material Event & Risk Signal API reads official, free, keyless **SEC EDGAR** data — the submissions JSON (`data.sec.gov/submissions/CIK##########.json`, including EDGAR's structured Form 8-K `items` field such as `"1.05,9.01"`), the company ticker → CIK map (`www.sec.gov/files/company_tickers.json`) and EDGAR full-text search (`efts.sec.gov/LATEST/search-index`) — and returns a normalized JSON response.

Send a `ticker` or `cik` (or run a market-wide scan for cyber incidents / executive changes) and get back:

- **`event_severity_score` (0–100)** + **`alert_level`** (`critical` / `high` / `medium` / `low` / `info`) with an auditable `score_breakdown`:
  `event_severity_score = min(100, round(top_item_base_score + 0.15 × sum(other non-routine item base scores ≥ 40)))`
- **`primary_category`** + **`categories`** — `cyber_incident`, `leadership_change`, `restatement`, `bankruptcy`, `material_agreement`, `agreement_termination`, `impairment`, `delisting`, `auditor_change`, `change_of_control`, `debt_acceleration`, `acquisition_disposition`, `earnings`, …
- **`summary_signals`** — plain-language signals an AI agent can act on, e.g. `"Item 1.05 — Material cybersecurity incident disclosed — assess breach scope, data exposure and incident-response status."`
- **`company_risk_score` (0–100)** — company-level roll-up over the window (`top non-routine event + min(10, 2 × count(other non-routine events ≥ 50))`; routine earnings/exhibit filings never contribute), plus `category_counts`, `item_counts` and `latest_material_event`.
- **`filing_url` / `document_url`** — official SEC EDGAR links for every event (the index page and the primary 8-K document).
- **`evidence`** — data source, window (`as_of`, `window_start`, `window_end`), request counters, EDGAR full-text search totals (`efts_total_matches`, `efts_hits_scanned`, `search_truncated`).

### Endpoints

| Method | Path | operationId (MCP tool name) | What it does |
| --- | --- | --- | --- |
| GET | `/health` | `health_check` | Liveness probe |
| POST | `/v1/company-events` | `company_8k_events` | All Form 8-K events for one company (ticker or CIK) in a window, scored, with company risk roll-up |
| POST | `/v1/cyber-incidents` | `cyber_incident_8k_events` | Item 1.05 material cybersecurity incidents — one company or market-wide |
| POST | `/v1/executive-changes` | `executive_change_8k_events` | Item 5.02 director/officer changes — one company or market-wide |

### MCP-ready (AI agents can call and pay per call)

The OpenAPI spec uses stable `operationId`s, complete JSON schemas and rich descriptions, so API.market can auto-generate an MCP endpoint (Streamable HTTP). The operations become these MCP tools:

| MCP tool | Input |
| --- | --- |
| `company_8k_events` | `{ticker? ǀ cik?, days?, item_codes?, min_severity_score?, include_routine?, include_amendments?, sort?, limit?, as_of?}` |
| `cyber_incident_8k_events` | `{ticker?, cik?, days?, min_severity_score?, include_amendments?, sort?, limit?, as_of?}` |
| `executive_change_8k_events` | `{ticker?, cik?, days?, min_severity_score?, include_amendments?, sort?, limit?, as_of?}` |
| `health_check` | none |

Suggested MCP tool description overrides (if API.market lets you edit them):

> **company_8k_events** — Return every SEC Form 8-K filing for one U.S. public company (ticker or CIK) in a look-back window, scored 0–100 from the official 8-K item codes (e.g. 1.05 cyber incident, 4.02 restatement, 5.02 leadership change, 1.03 bankruptcy). Includes event_severity_score, alert_level, primary_category, summary_signals, company_risk_score, company profile and official SEC filing links.

> **cyber_incident_8k_events** — Find SEC Form 8-K Item 1.05 material cybersecurity incident filings — for one company or market-wide across all filers in the last N days. Returns scored events (base 92 → critical), affected companies, filing links and summary signals.

> **executive_change_8k_events** — Find SEC Form 8-K Item 5.02 director/officer departure, election or appointment filings — for one company or market-wide in the last N days. Returns scored events (base 62 → high), affected companies, filing links and summary signals.

Every response is a self-describing JSON envelope: `api_version`, `service`, `endpoint`, `request_id`, `generated_at`, then `query`, the results and `disclaimer`. No state is stored between calls and no login is needed.

## Pricing plans (API.market)

| Plan | Price | Quota | Notes |
| --- | --- | --- | --- |
| **Free trial** | $0 | 50 calls / 7 days (HARD) | Evaluation, single-company lookups |
| **Pro** | $19 / mo | 1,000 requests / month | Researchers / analysts tracking a watchlist of companies |
| **Ultra** | $49 / mo | 5,000 requests / month | High-volume market-wide monitoring and agent pipelines |

Suggested rate limit: Free 1 req/s, Pro/Ultra 5 req/s.

## Example requests

### Company events — Apple, last 2 years

```bash
curl -X POST "https://sec-8k-signals-api.onrender.com/v1/company-events" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $API_MARKET_KEY" \
  -d '{"ticker": "AAPL", "days": 730, "limit": 10}'
```

### Company events — cyber incidents only (Item 1.05) for one CIK

```bash
curl -X POST "https://sec-8k-signals-api.onrender.com/v1/company-events" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $API_MARKET_KEY" \
  -d '{"cik": "1020859", "days": 1825, "item_codes": ["1.05"]}'
```

### Market-wide cyber incidents — last 90 days

```bash
curl -X POST "https://sec-8k-signals-api.onrender.com/v1/cyber-incidents" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $API_MARKET_KEY" \
  -d '{"days": 90, "limit": 25}'
```

### Market-wide executive changes — last 7 days

```bash
curl -X POST "https://sec-8k-signals-api.onrender.com/v1/executive-changes" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $API_MARKET_KEY" \
  -d '{"days": 7, "limit": 25}'
```

### One company's executive changes

```bash
curl -X POST "https://sec-8k-signals-api.onrender.com/v1/executive-changes" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $API_MARKET_KEY" \
  -d '{"ticker": "AAPL", "days": 730}'
```

> The auth header name above is an example — use the exact header API.market shows for your listing. The service itself only checks the optional `X-RapidAPI-Proxy-Secret` header when `RAPIDAPI_PROXY_SECRET` is set, so the same deployment works behind both marketplaces.

## Sample response excerpt (`POST /v1/company-events`, AAPL)

```json
{
  "api_version": "1.0.0",
  "service": "sec-8k-signal-api",
  "endpoint": "company_events",
  "request_id": "12d72431184d",
  "generated_at": "2026-12-22T23:41:36Z",
  "query": {
    "ticker": "AAPL",
    "cik": "0000320193",
    "days": 730,
    "item_codes": null,
    "min_severity_score": 0,
    "include_routine": true,
    "include_amendments": true,
    "sort": "date_desc",
    "limit": 5,
    "as_of": "2026-12-22",
    "window_start": "2024-12-22",
    "window_end": "2026-12-22"
  },
  "company": {
    "cik": "0000320193",
    "cik_int": 320193,
    "name": "Apple Inc.",
    "ticker": "AAPL",
    "tickers": ["AAPL"],
    "exchanges": ["Nasdaq"],
    "sic": "3571",
    "sic_description": "Electronic Computers",
    "fiscal_year_end": "0925",
    "category": "Large accelerated filer",
    "state_of_incorporation": "CA"
  },
  "summary": {
    "8k_filings_matched": 19,
    "non_routine_event_count": 7,
    "routine_event_count": 12,
    "material_event_count": 7,
    "max_event_severity_score": 62,
    "max_event_alert_level": "high",
    "company_risk_score": 72,
    "alert_level": "high",
    "category_counts": {"other_events": 2, "earnings": 8, "leadership_change": 7, "shareholder_vote": 2},
    "latest_material_event": {
      "accession_number": "0001140361-26-035325",
      "filing_date": "2026-09-01",
      "form": "8-K/A",
      "item_codes": ["5.02"],
      "primary_category": "leadership_change",
      "event_severity_score": 62,
      "alert_level": "high",
      "filing_url": "https://www.sec.gov/Archives/edgar/data/320193/000114036126035325/0001140361-26-035325-index.htm"
    },
    "summary_signals": [
      "19 Form 8-K filing(s) matched in the 730-day window ending 2026-12-22 (7 non-routine, 7 material ≥40); highest event severity 62 (high).",
      "Company risk score 72 (high) from 7 non-routine 8-K event(s); routine earnings/exhibit filings excluded."
    ]
  },
  "events": [
    {
      "accession_number": "0001140361-26-042798",
      "form": "8-K",
      "is_amendment": false,
      "filing_date": "2026-11-09",
      "report_date": "2026-11-05",
      "items_raw": "8.01,9.01",
      "item_codes": ["8.01", "9.01"],
      "event_severity_score": 25,
      "alert_level": "low",
      "primary_category": "other_events",
      "categories": ["other_events", "exhibits"],
      "is_routine": true,
      "data_quality": "ok",
      "summary_signals": [
        "Item 8.01 — Other events — voluntary event disclosure.",
        "Item 9.01 — Financial statements and exhibits filed — routine companion item."
      ],
      "filing_url": "https://www.sec.gov/Archives/edgar/data/320193/000114036126042798/0001140361-26-042798-index.htm",
      "document_url": "https://www.sec.gov/Archives/edgar/data/320193/000114036126042798/ef20085077_8k.htm"
    }
  ]
}
```

Sample response excerpt (`POST /v1/cyber-incidents`, market-wide):

```json
{
  "endpoint": "cyber_incidents",
  "query": {"item_code": "1.05", "scope": "market", "days": 90, "as_of": "2026-12-22", "window_start": "2026-09-23"},
  "summary": {
    "source_mode": "edgar_full_text_search",
    "total_matches": 9,
    "hits_scanned": 9,
    "search_truncated": false,
    "events_matched": 4,
    "companies_affected": 4,
    "max_event_severity_score": 92,
    "alert_level": "critical",
    "summary_signals": [
      "4 Item 1.05 Form 8-K filing(s) from 4 company(ies) in the 90-day window ending 2026-12-22; highest event severity 92 (critical)."
    ]
  },
  "events": [
    {
      "cik": "0000315709",
      "company_name": "INTERNATIONAL BANCSHARES CORP",
      "ticker": "IBOC",
      "filing_date": "2026-12-08",
      "item_codes": ["1.05"],
      "event_severity_score": 92,
      "alert_level": "critical",
      "primary_category": "cyber_incident",
      "summary_signals": ["Item 1.05 — Material cybersecurity incident disclosed — assess breach scope, data exposure and incident-response status."],
      "filing_url": "https://www.sec.gov/Archives/edgar/data/315709/000110465926135614/0001104659-26-135614-index.htm"
    }
  ]
}
```

Full real responses for every endpoint: `docs/SAMPLE_OUTPUT.md`.

## Scoring model (v1.0)

```
event_severity_score = min(100, round(top_item_base_score + 0.15 × sum(other non-routine item base scores ≥ 40)))

company_risk_score  = min(100, round(top non-routine event score + min(10, 2 × count(other non-routine events ≥ 50))))
                      0 when the company has no non-routine 8-K in the window

alert_level:  critical 80–100 · high 60–79 · medium 40–59 · low 20–39 · info 0–19
```

| Item | Event | Base | Routine |
| --- | --- | --- | --- |
| 1.03 | Bankruptcy or receivership | 100 | |
| 1.05 | Material cybersecurity incident | 92 | |
| 4.02 | Non-reliance on prior financials (restatement) | 90 | |
| 2.06 | Material impairment | 85 | |
| 5.01 | Change in control | 82 | |
| 3.01 | Delisting / listing-standard failure | 80 | |
| 2.04 | Debt acceleration / trigger event | 78 | |
| 4.01 | Change in certifying accountant | 74 | |
| 1.02 | Termination of a material agreement | 72 | |
| 2.01 | Completed acquisition or disposition | 70 | |
| 2.05 | Exit or disposal costs | 68 | |
| 1.01 | Entry into a material agreement | 65 | |
| 5.02 | Director/officer departure, election or appointment | 62 | |
| 6.04 | Failure to make a required distribution (ABS) | 62 | |
| 1.04 | Mine safety shutdown / violation | 58 | |
| 3.03 | Material modification to security-holder rights | 58 | |
| 2.03 | New direct financial obligation | 55 | |
| 5.04 | Temporary benefit-plan trading suspension | 50 | |
| 2.02 | Results of operations (earnings) | 50 | routine |
| 5.03 | Bylaws/articles/fiscal-year amendment | 45 | |
| 5.06 | Change in shell-company status | 40 | |
| 3.02 | Unregistered equity sale | 35 | |
| 6.02 / 6.03 | ABS servicer/trustee or credit-enhancement change | 35 | |
| 5.05 | Code of ethics amendment / waiver | 30 | |
| 7.01 | Regulation FD disclosure | 25 | routine |
| 8.01 | Other events | 25 | routine |
| 5.07 | Shareholder vote results | 20 | routine |
| 6.01 / 6.05 | ABS disclosures | 15 | routine |
| 9.01 | Financial statements and exhibits | 5 | routine |

- **Routine items never compound:** `2.02`, `5.07`, `6.01`, `6.05`, `7.01`, `8.01`, `9.01` are scored individually but excluded from the event accumulation term and from `company_risk_score`.
- **Multi-item filings compound:** e.g. `1.01` + `2.03` → `65 + 0.15 × 55 = 73.25 → 73`; `1.05` + `5.02` → `101.3 → capped 100`.

### What it can and cannot do (be honest with buyers)

- **It uses Form 8-K item metadata only** (item codes, form type, filing/report dates, acceptance date) — it does not read the narrative text. Within Item 5.02 it cannot tell a CEO resignation from a routine director appointment; within Item 1.05 it cannot quantify the breach. Always verify against the linked SEC filing.
- `filings.recent` covers the latest ~1,000 filings per CIK (typically 5–10+ years). `evidence.window_covers_scope` reports whether the requested window predates that scope.
- Market-wide scans use EDGAR full-text search (relevance-ranked, 100 hits per page, capped at 5 pages = 500 scanned hits per call) and then keep only hits whose structured `items` contains the target code; check `evidence.search_truncated`. For dense windows (e.g. Item 5.02 over 30+ days), narrow `days` or scope by `ticker`/`cik`.
- Ticker resolution uses SEC `company_tickers.json` (e.g. `BRK.B` is accepted as an alias of `BRK-B`). CIKs are zero-padded internally.
- Informational signal scoring only — not investment, legal or accounting advice. Independent tool, not affiliated with or endorsed by the U.S. Securities and Exchange Commission.

## Error codes

| HTTP | Meaning |
| --- | --- |
| 200 | OK |
| 401 | Missing/invalid `X-RapidAPI-Proxy-Secret` (only when `RAPIDAPI_PROXY_SECRET` is set on the server) |
| 422 | Invalid input: missing `ticker`/`cik`, unknown ticker, ticker↔CIK mismatch, unknown CIK (EDGAR 404), invalid/unsupported CIK format, `days`/`limit`/`min_severity_score` out of range, bad `sort`, invalid Form 8-K item code (`item_codes`), invalid `as_of` date |
| 503 | SEC EDGAR unreachable, refused (HTTP 403/429 — check `SEC_EDGAR_USER_AGENT`), or returned an unusable response |

## API.market publish checklist

1. Deploy the service (Render free — `render.yaml` included — or Docker) and confirm `GET /health` → `{"status":"ok"}`.
2. Set `SEC_EDGAR_USER_AGENT` to a descriptive agent string with your contact email before going live.
3. In API.market dashboard: **Create API → Import from OpenAPI** and upload `docs/openapi.json` (or paste the deployed `/openapi.json`).
4. Set base URL to `https://<service>` and configure auth as API.market requires.
5. Check that API.market auto-generated the MCP endpoint and exposes the 4 tools (`health_check`, `company_8k_events`, `cyber_incident_8k_events`, `executive_change_8k_events`).
6. Create the plans (Free trial $0 · 50 calls / 7 days HARD limit · Pro $19 1,000/mo · Ultra $49 5,000/mo).
7. Test an end-to-end call through the marketplace and through the MCP endpoint.

## Notes

- **Stateless / no retention:** requests are processed in memory only. Upstream responses are cached in-process (submissions 5 min per CIK, tickers 24 h, EDGAR full-text search 5 min — configurable via `SUBMISSIONS_CACHE_TTL_SECONDS`, `TICKERS_CACHE_TTL_SECONDS`, `EFTS_CACHE_TTL_SECONDS`).
- **Render free tier:** sleeps after ~15 min idle; first call can take ~30–60 s to wake. Upgrade the instance for SLA-sensitive agents.
- **Be polite to SEC EDGAR:** the client is sequential and caches responses; market-wide scans fetch at most 5 search pages (500 hits) per call. EDGAR full-text search occasionally returns transient HTTP 500s — the client retries twice before returning 503.
- **Not affiliated** with the U.S. Securities and Exchange Commission. SEC EDGAR data is public domain; this product adds normalization, scoring and agent-ready signals.
