# RapidAPI Listing — SEC EDGAR 8-K Material Event & Risk Signal API

Copy-paste copy for the RapidAPI Hub listing form. Everything below is English (buyer-facing).

## Listing fields

| Field | Value |
| --- | --- |
| **API Name** | SEC EDGAR 8-K Material Event & Risk Signal API |
| **Title (≤ 50 chars)** | SEC 8-K Material Event Risk Signal API |
| **One-line summary** | Score U.S. public companies' SEC Form 8-K filings — 0–100 severity score, alert level, event category, signals (MCP-ready) |
| **Category** | Finance → Data & Analytics (secondary: Business) |
| **Tags / keywords** | sec, edgar, 8-k, form 8k, filings, material events, risk signal, cyber incident, item 1.05, item 5.02, executive changes, restatement, bankruptcy, stock research, financial data, mcp |
| **Base URL** | `https://sec-8k-signal-api.onrender.com` (replace with your Render URL) |
| **OpenAPI import** | Upload `docs/openapi.json` (RapidAPI → Add API → Import OpenAPI) |
| **Auth** | API Key (RapidAPI managed: `X-RapidAPI-Key` + `X-RapidAPI-Host`) |
| **Proxy secret** | Optional `X-RapidAPI-Proxy-Secret` (set `RAPIDAPI_PROXY_SECRET` on the server and the same value in RapidAPI's Secret Headers) |
| **Health check** | `GET /health` → `{"status":"ok"}` |

## Short description (≤ 160 chars)

Score U.S. public companies' SEC Form 8-K filings: item-based 0–100 severity score, alert level, event category, signals.

## Long description (Markdown for the listing page)

**Know in one call which SEC Form 8-K events a U.S. public company just disclosed — and how severe they are.**

SEC EDGAR 8-K Material Event & Risk Signal API reads official, free, keyless **SEC EDGAR** data and turns Form 8-K filings into one normalized, decision-ready JSON response built for equity researchers, risk teams, financial-news pipelines and AI agents:

- **`POST /v1/company-events`** — send `ticker` or `cik`, plus optional `days`, `item_codes`, `min_severity_score`, `include_routine`, `sort`, `limit`, `as_of` and get back:
  - **`event_severity_score` (0–100)** + **`alert_level`** (`critical` / `high` / `medium` / `low` / `info`) with an auditable `score_breakdown`
  - **`primary_category`** + **`categories`** — `cyber_incident`, `leadership_change`, `restatement`, `bankruptcy`, `material_agreement`, `agreement_termination`, `impairment`, `delisting`, `auditor_change`, `change_of_control`, `debt_acceleration`, `acquisition_disposition`, `earnings`, …
  - **`summary_signals`** — plain-language signals an AI agent can branch on
  - **`item_codes`** + **`item_details`** — the official 8-K item codes EDGAR published for the filing (e.g. `1.05`, `4.02`, `5.02`)
  - **`company_risk_score` (0–100)** in `summary` — roll-up across the window (non-routine events only, routine earnings/exhibits excluded), plus `category_counts`, `item_counts`, `latest_material_event`
  - **`filing_url`** / **`document_url`** — official SEC EDGAR links for every event
  - **`evidence`** — source, look-back window (`as_of`, `window_start`), request counters and scope facts
- **`POST /v1/cyber-incidents`** — Item 1.05 material cybersecurity incident 8-Ks: pass `ticker`/`cik` for one company or omit both for a market-wide EDGAR full-text scan (e.g. last 90 days). Returns scored events (base 92 → `critical`), affected companies (`top_companies`) and filing links.
- **`POST /v1/executive-changes`** — Item 5.02 director/officer departure, election or appointment 8-Ks: one company or market-wide (default last 14 days). Returns scored events (base 62 → `high`), affected companies and filing links.

### Requests

| Endpoint | operationId | Body (key fields) |
| --- | --- | --- |
| `GET /health` | `health_check` | — |
| `POST /v1/company-events` | `company_8k_events` | `ticker` or `cik` (one required), `days` (default 365, max 1825), `item_codes` (string[] or comma-separated), `min_severity_score` (0–100), `include_routine` (default true), `include_amendments` (default true), `sort` (`date_desc` / `severity_desc`), `limit` (default 25, max 100), `as_of` (YYYY-MM-DD, default today UTC) |
| `POST /v1/cyber-incidents` | `cyber_incident_8k_events` | optional `ticker`/`cik`, `days` (default 90, max 730), `min_severity_score`, `include_amendments`, `sort`, `limit`, `as_of` |
| `POST /v1/executive-changes` | `executive_change_8k_events` | optional `ticker`/`cik`, `days` (default 14, max 730), `min_severity_score`, `include_amendments`, `sort`, `limit`, `as_of` |

`ticker` accepts SEC tickers (case-insensitive; `BRK.B` → `BRK-B` alias accepted). `cik` accepts 1–10 digits (optionally `CIK…` prefix).

### Scoring model (v1.0, auditable)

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
- Unknown item codes get base 35 (`other`); filings with an empty EDGAR `items` field get score 0, `alert_level: info`, `data_quality: items_missing`.

### What it can and cannot do (be honest with buyers)

- **It uses Form 8-K item metadata only** (item codes, form type, filing/report dates, acceptance date) — it does not read the narrative text. Within Item 5.02 it cannot tell a CEO resignation from a routine director appointment; within Item 1.05 it cannot quantify the breach. Always verify against the linked SEC filing.
- `filings.recent` covers the latest ~1,000 filings per CIK (typically 5–10+ years). `evidence.window_covers_scope` reports whether the requested window predates that scope.
- Market-wide scans use EDGAR full-text search (relevance-ranked, 100 hits per page, capped at 5 pages = 500 scanned hits per call) and then keep only hits whose structured `items` contains the target code; check `evidence.search_truncated`. For dense windows (e.g. Item 5.02 over 30+ days), narrow `days` or scope by `ticker`/`cik`.
- Informational signal scoring only — not investment, legal or accounting advice. Independent tool, not affiliated with or endorsed by the U.S. Securities and Exchange Commission.

## Endpoints

| Method | Path | operationId | Description |
| --- | --- | --- | --- |
| GET | `/health` | `health_check` | Liveness probe |
| POST | `/v1/company-events` | `company_8k_events` | Scored Form 8-K events for one company (ticker or CIK) |
| POST | `/v1/cyber-incidents` | `cyber_incident_8k_events` | Item 1.05 material cybersecurity incidents (company or market-wide) |
| POST | `/v1/executive-changes` | `executive_change_8k_events` | Item 5.02 director/officer changes (company or market-wide) |

## Pricing plans (RapidAPI)

| Plan | Price | Quota | Notes |
| --- | --- | --- | --- |
| **Free** | $0 / mo | 20 requests / month | Evaluation, single-company lookups |
| **Pro** | $19 / mo | 1,000 requests / month | Researchers / analysts tracking a watchlist of companies |
| **Ultra** | $49 / mo | 5,000 requests / month | High-volume market-wide monitoring and agent pipelines |

Suggested RapidAPI settings: hard quota per plan (no pay-per-request overage), Free plan rate limit 1 request/second, Pro/Ultra 5 requests/second.

## Example requests

### 1) Company events — Apple, last 2 years

```bash
curl -X POST "https://sec-8k-signal-api.onrender.com/v1/company-events" \
  -H "Content-Type: application/json" \
  -H "X-RapidAPI-Key: $RAPIDAPI_KEY" \
  -H "X-RapidAPI-Host: sec-8k-signal-api.p.rapidapi.com" \
  -d '{"ticker": "AAPL", "days": 730, "limit": 10}'
```

### 2) Company events — Item 1.05 cyber incidents only (United Natural Foods, CIK 1020859)

```bash
curl -X POST "https://sec-8k-signal-api.onrender.com/v1/company-events" \
  -H "Content-Type: application/json" \
  -H "X-RapidAPI-Key: $RAPIDAPI_KEY" \
  -H "X-RapidAPI-Host: sec-8k-signal-api.p.rapidapi.com" \
  -d '{"cik": "1020859", "days": 1825, "item_codes": ["1.05"]}'
```

### 3) Market-wide cyber incidents — last 90 days

```bash
curl -X POST "https://sec-8k-signal-api.onrender.com/v1/cyber-incidents" \
  -H "Content-Type: application/json" \
  -H "X-RapidAPI-Key: $RAPIDAPI_KEY" \
  -H "X-RapidAPI-Host: sec-8k-signal-api.p.rapidapi.com" \
  -d '{"days": 90, "limit": 25}'
```

### 4) Market-wide executive changes — last 7 days

```bash
curl -X POST "https://sec-8k-signal-api.onrender.com/v1/executive-changes" \
  -H "Content-Type: application/json" \
  -H "X-RapidAPI-Key: $RAPIDAPI_KEY" \
  -H "X-RapidAPI-Host: sec-8k-signal-api.p.rapidapi.com" \
  -d '{"days": 7, "limit": 25}'
```

### 5) One company's executive changes

```bash
curl -X POST "https://sec-8k-signal-api.onrender.com/v1/executive-changes" \
  -H "Content-Type: application/json" \
  -H "X-RapidAPI-Key: $RAPIDAPI_KEY" \
  -H "X-RapidAPI-Host: sec-8k-signal-api.p.rapidapi.com" \
  -d '{"ticker": "AAPL", "days": 730}'
```

## Sample response excerpt (`POST /v1/cyber-incidents`, market-wide)

```json
{
  "api_version": "1.0.0",
  "service": "sec-8k-signal-api",
  "endpoint": "cyber_incidents",
  "request_id": "42f15c2fc1ca",
  "generated_at": "2026-12-22T23:42:00Z",
  "query": {
    "ticker": null,
    "cik": null,
    "item_code": "1.05",
    "scope": "market",
    "days": 90,
    "min_severity_score": 0,
    "include_amendments": true,
    "sort": "date_desc",
    "limit": 10,
    "as_of": "2026-12-22",
    "window_start": "2026-09-23",
    "window_end": "2026-12-22"
  },
  "company": null,
  "summary": {
    "source_mode": "edgar_full_text_search",
    "total_matches": 9,
    "hits_scanned": 9,
    "search_truncated": false,
    "pages_scanned": 1,
    "events_matched": 4,
    "events_returned": 4,
    "events_truncated": false,
    "companies_affected": 4,
    "max_event_severity_score": 92,
    "alert_level": "critical",
    "top_companies": [
      {
        "cik": "0000315709",
        "company_name": "INTERNATIONAL BANCSHARES CORP",
        "ticker": "IBOC",
        "event_count": 1,
        "max_event_severity_score": 92,
        "latest_filing_date": "2026-12-08"
      }
    ],
    "summary_signals": [
      "4 Item 1.05 Form 8-K filing(s) from 4 company(ies) in the 90-day window ending 2026-12-22; highest event severity 92 (critical).",
      "2026-12-08 · INTERNATIONAL BANCSHARES CORP (IBOC) · Item 1.05 — severity 92 (critical)."
    ]
  },
  "events": [
    {
      "cik": "0000315709",
      "company_name": "INTERNATIONAL BANCSHARES CORP",
      "ticker": "IBOC",
      "tickers": ["IBOC"],
      "sic": "6022",
      "location": "Laredo, TX",
      "accession_number": "0001104659-26-135614",
      "form": "8-K",
      "is_amendment": false,
      "filing_date": "2026-12-08",
      "report_date": "2026-12-02",
      "items_raw": "1.05",
      "item_codes": ["1.05"],
      "primary_document": "iboc-20261202x8k.htm",
      "filing_url": "https://www.sec.gov/Archives/edgar/data/315709/000110465926135614/0001104659-26-135614-index.htm",
      "document_url": "https://www.sec.gov/Archives/edgar/data/315709/000110465926135614/iboc-20261202x8k.htm",
      "event_severity_score": 92,
      "alert_level": "critical",
      "primary_category": "cyber_incident",
      "categories": ["cyber_incident"],
      "is_routine": false,
      "data_quality": "ok",
      "summary_signals": [
        "Item 1.05 — Material cybersecurity incident disclosed — assess breach scope, data exposure and incident-response status."
      ]
    }
  ]
}
```

Full real responses for every endpoint: `docs/SAMPLE_OUTPUT.md`.

## Error codes

| HTTP | Meaning |
| --- | --- |
| 200 | OK |
| 401 | Missing/invalid `X-RapidAPI-Proxy-Secret` (only when `RAPIDAPI_PROXY_SECRET` is set on the server) |
| 422 | Invalid input: missing `ticker`/`cik`, unknown ticker, ticker↔CIK mismatch, unknown CIK (EDGAR 404), invalid/unsupported CIK format, `days`/`limit`/`min_severity_score` out of range, bad `sort`, invalid Form 8-K item code (`item_codes`), invalid `as_of` date |
| 503 | SEC EDGAR unreachable, refused (HTTP 403/429 — check `SEC_EDGAR_USER_AGENT`), or returned an unusable response |

## RapidAPI publish checklist

1. Deploy the service (Render free — `render.yaml` included — or Docker) and confirm `GET /health` → `{"status":"ok"}`.
2. Set `SEC_EDGAR_USER_AGENT` to a descriptive agent string with your contact email before going live.
3. In RapidAPI Studio: **Add API → Import OpenAPI** and upload `docs/openapi.json` (or paste the deployed `/openapi.json`).
4. Set the base URL to `https://<service>` (RapidAPI proxies it; the host becomes `<name>.p.rapidapi.com`).
5. Set auth to API Key (`X-RapidAPI-Key`); optionally set `RAPIDAPI_PROXY_SECRET` and the matching `X-RapidAPI-Proxy-Secret` Secret Header.
6. Create the plans (Free 20/mo · Pro $19 1,000/mo · Ultra $49 5,000/mo) with hard quotas and rate limits.
7. Test all four operations through the RapidAPI gateway.

## Notes

- **Stateless / no retention:** requests are processed in memory only. Upstream responses are cached in-process (submissions 5 min per CIK, tickers 24 h, EDGAR full-text search 5 min — configurable via `SUBMISSIONS_CACHE_TTL_SECONDS`, `TICKERS_CACHE_TTL_SECONDS`, `EFTS_CACHE_TTL_SECONDS`).
- **Render free tier:** sleeps after ~15 min idle; first call can take ~30–60 s to wake. Upgrade the instance for SLA-sensitive agents.
- **Be polite to SEC EDGAR:** the client is sequential and caches responses; market-wide scans fetch at most 5 search pages (500 hits) per call. EDGAR full-text search occasionally returns transient HTTP 500s — the client retries twice before returning 503.
- **Not affiliated** with the U.S. Securities and Exchange Commission. SEC EDGAR data is public domain; this product adds normalization, scoring and agent-ready signals.
