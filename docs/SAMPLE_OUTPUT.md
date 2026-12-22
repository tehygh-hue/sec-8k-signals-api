# SAMPLE_OUTPUT — SEC EDGAR 8-K Material Event & Risk Signal API

- Generated: 2026-12-22T23:42:03+00:00
- API version: **1.0.0** · service: `sec-8k-signal-api`
- pytest result (mock + live): `54 passed in 6.04s`

All responses below were produced live: FastAPI `TestClient` → real SEC EDGAR endpoints (`data.sec.gov/submissions/CIK##########.json`, `www.sec.gov/files/company_tickers.json`, `efts.sec.gov/LATEST/search-index`; no API keys, declarative User-Agent). SEC filing data changes as companies file new 8-Ks, so counts, dates and scores may differ when you re-run. Every response is wrapped in the common envelope (`api_version`, `service`, `endpoint`, `request_id`, `generated_at`). The identical `scoring_model` block (full item base-score table) is returned by every endpoint and omitted from the JSON below for brevity — see `GET /` for the same table.

## 1. GET /health

```json
{
  "status": "ok",
  "service": "sec-8k-signal-api",
  "version": "1.0.0",
  "sources": [
    "sec_edgar_submissions",
    "sec_edgar_full_text_search",
    "sec_edgar_company_tickers"
  ]
}
```

## 2. POST /v1/company-events — Apple (AAPL), last 730 days, limit 5

```bash
curl -X POST "$BASE_URL/v1/company-events" -H "Content-Type: application/json" \
  -d '{"ticker": "AAPL", "days": 730, "limit": 5}'
```

Result: `8k_filings_matched` **19** · `non_routine_event_count` **7** · `max_event_severity_score` **62** · `company_risk_score` **72** (high) · `events_returned` **5** of **19** matched (pool also contains routine earnings/exhibit filings).

Company profile: `{"cik": "0000320193", "cik_int": 320193, "name": "Apple Inc.", "ticker": "AAPL", "tickers": ["AAPL"], "exchanges": ["Nasdaq"], "sic": "3571", "sic_description": "Electronic Computers", "fiscal_year_end": "0925", "category": "Large accelerated filer", "state_of_incorporation": "CA", "website": ""}`

Summary signals:

- 19 Form 8-K filing(s) matched in the 730-day window ending 2026-12-22 (7 non-routine, 7 material ≥40); highest event severity 62 (high).
- Company risk score 72 (high) from 7 non-routine 8-K event(s); routine earnings/exhibit filings excluded.
- 2026-09-01 · Item 5.02 · leadership_change — severity 62 (high).
- 2026-04-20 · Item 5.02 · leadership_change — severity 62 (high).
- 2026-01-02 · Item 5.02 · leadership_change — severity 62 (high).

Response (full JSON for `limit=5`):

```json
{
  "api_version": "1.0.0",
  "service": "sec-8k-signal-api",
  "endpoint": "company_events",
  "request_id": "0c68b8811ecd",
  "generated_at": "2026-12-22T23:41:59Z",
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
    "tickers": [
      "AAPL"
    ],
    "exchanges": [
      "Nasdaq"
    ],
    "sic": "3571",
    "sic_description": "Electronic Computers",
    "fiscal_year_end": "0925",
    "category": "Large accelerated filer",
    "state_of_incorporation": "CA",
    "website": ""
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
    "company_risk_breakdown": {
      "top_non_routine_event_score": 62,
      "additional_non_routine_events_ge_50": 6,
      "repeat_bonus_per_event": 2,
      "repeat_bonus_cap": 10,
      "repeat_bonus": 10,
      "raw_total": 72.0,
      "final_score": 72,
      "score_capped": false
    },
    "category_counts": {
      "other_events": 2,
      "earnings": 8,
      "leadership_change": 7,
      "shareholder_vote": 2
    },
    "item_counts": {
      "8.01": 2,
      "9.01": 11,
      "2.02": 8,
      "5.02": 7,
      "5.07": 2
    },
    "latest_material_event": {
      "accession_number": "0001140361-26-035325",
      "filing_date": "2026-09-01",
      "form": "8-K/A",
      "item_codes": [
        "5.02"
      ],
      "primary_category": "leadership_change",
      "event_severity_score": 62,
      "alert_level": "high",
      "filing_url": "https://www.sec.gov/Archives/edgar/data/320193/000114036126035325/0001140361-26-035325-index.htm"
    },
    "summary_signals": [
      "19 Form 8-K filing(s) matched in the 730-day window ending 2026-12-22 (7 non-routine, 7 material ≥40); highest event severity 62 (high).",
      "Company risk score 72 (high) from 7 non-routine 8-K event(s); routine earnings/exhibit filings excluded.",
      "2026-09-01 · Item 5.02 · leadership_change — severity 62 (high).",
      "2026-04-20 · Item 5.02 · leadership_change — severity 62 (high).",
      "2026-01-02 · Item 5.02 · leadership_change — severity 62 (high)."
    ],
    "events_returned": 5,
    "events_truncated": true
  },
  "events": [
    {
      "accession_number": "0001140361-26-042798",
      "form": "8-K",
      "is_amendment": false,
      "filing_date": "2026-11-09",
      "report_date": "2026-11-05",
      "acceptance_datetime": "2026-11-09T21:30:40.000Z",
      "items_raw": "8.01,9.01",
      "item_codes": [
        "8.01",
        "9.01"
      ],
      "primary_document": "ef20085077_8k.htm",
      "filing_url": "https://www.sec.gov/Archives/edgar/data/320193/000114036126042798/0001140361-26-042798-index.htm",
      "document_url": "https://www.sec.gov/Archives/edgar/data/320193/000114036126042798/ef20085077_8k.htm",
      "event_severity_score": 25,
      "alert_level": "low",
      "primary_category": "other_events",
      "categories": [
        "other_events",
        "exhibits"
      ],
      "item_details": [
        {
          "code": "8.01",
          "label": "Other Events",
          "category": "other_events",
          "base_score": 25,
          "routine": true
        },
        {
          "code": "9.01",
          "label": "Financial Statements and Exhibits",
          "category": "exhibits",
          "base_score": 5,
          "routine": true
        }
      ],
      "is_routine": true,
      "data_quality": "ok",
      "summary_signals": [
        "Item 8.01 — Other events — voluntary event disclosure.",
        "Item 9.01 — Financial statements and exhibits filed — routine companion item."
      ],
      "score_breakdown": {
        "formula": "min(100, round(top_item_base_score + 0.15 * sum(other non-routine item base scores >= 40)))",
        "top_item_code": "8.01",
        "top_item_score": 25.0,
        "secondary_item_codes": [],
        "secondary_points": 0.0,
        "raw_total": 25.0,
        "final_score": 25,
        "score_capped": false
      }
    },
    {
      "accession_number": "0000320193-26-000024",
      "form": "8-K",
      "is_amendment": false,
      "filing_date": "2026-11-02",
      "report_date": "2026-11-02",
      "acceptance_datetime": "2026-11-02T21:30:23.000Z",
      "items_raw": "2.02,9.01",
      "item_codes": [
        "2.02",
        "9.01"
      ],
      "primary_document": "aapl-20261102.htm",
      "filing_url": "https://www.sec.gov/Archives/edgar/data/320193/000032019326000024/0000320193-26-000024-index.htm",
      "document_url": "https://www.sec.gov/Archives/edgar/data/320193/000032019326000024/aapl-20261102.htm",
      "event_severity_score": 50,
      "alert_level": "medium",
      "primary_category": "earnings",
      "categories": [
        "earnings",
        "exhibits"
      ],
      "item_details": [
        {
          "code": "2.02",
          "label": "Results of Operations and Financial Condition",
          "category": "earnings",
          "base_score": 50,
          "routine": true
        },
        {
          "code": "9.01",
          "label": "Financial Statements and Exhibits",
          "category": "exhibits",
          "base_score": 5,
          "routine": true
        }
      ],
      "is_routine": true,
      "data_quality": "ok",
      "summary_signals": [
        "Item 2.02 — Quarterly or annual results (earnings) released — check revenue, EPS and guidance.",
        "Item 9.01 — Financial statements and exhibits filed — routine companion item."
      ],
      "score_breakdown": {
        "formula": "min(100, round(top_item_base_score + 0.15 * sum(other non-routine item base scores >= 40)))",
        "top_item_code": "2.02",
        "top_item_score": 50.0,
        "secondary_item_codes": [],
        "secondary_points": 0.0,
        "raw_total": 50.0,
        "final_score": 50,
        "score_capped": false
      }
    },
    {
      "accession_number": "0001140361-26-035325",
      "form": "8-K/A",
      "is_amendment": true,
      "filing_date": "2026-09-01",
      "report_date": "2026-04-17",
      "acceptance_datetime": "2026-09-01T20:30:35.000Z",
      "items_raw": "5.02",
      "item_codes": [
        "5.02"
      ],
      "primary_document": "ef20081427_8ka.htm",
      "filing_url": "https://www.sec.gov/Archives/edgar/data/320193/000114036126035325/0001140361-26-035325-index.htm",
      "document_url": "https://www.sec.gov/Archives/edgar/data/320193/000114036126035325/ef20081427_8ka.htm",
      "event_severity_score": 62,
      "alert_level": "high",
      "primary_category": "leadership_change",
      "categories": [
        "leadership_change"
      ],
      "item_details": [
        {
          "code": "5.02",
          "label": "Departure/Election/Appointment of Directors or Certain Officers",
          "category": "leadership_change",
          "base_score": 62,
          "routine": false
        }
      ],
      "is_routine": false,
      "data_quality": "ok",
      "summary_signals": [
        "Item 5.02 — Director or officer departure, election or appointment — leadership and compensation change."
      ],
      "score_breakdown": {
        "formula": "min(100, round(top_item_base_score + 0.15 * sum(other non-routine item base scores >= 40)))",
        "top_item_code": "5.02",
        "top_item_score": 62.0,
        "secondary_item_codes": [],
        "secondary_points": 0.0,
        "raw_total": 62.0,
        "final_score": 62,
        "score_capped": false
      }
    },
    {
      "accession_number": "0000320193-26-000018",
      "form": "8-K",
      "is_amendment": false,
      "filing_date": "2026-07-30",
      "report_date": "2026-07-30",
      "acceptance_datetime": "2026-07-30T20:30:28.000Z",
      "items_raw": "2.02,9.01",
      "item_codes": [
        "2.02",
        "9.01"
      ],
      "primary_document": "aapl-20260730.htm",
      "filing_url": "https://www.sec.gov/Archives/edgar/data/320193/000032019326000018/0000320193-26-000018-index.htm",
      "document_url": "https://www.sec.gov/Archives/edgar/data/320193/000032019326000018/aapl-20260730.htm",
      "event_severity_score": 50,
      "alert_level": "medium",
      "primary_category": "earnings",
      "categories": [
        "earnings",
        "exhibits"
      ],
      "item_details": [
        {
          "code": "2.02",
          "label": "Results of Operations and Financial Condition",
          "category": "earnings",
          "base_score": 50,
          "routine": true
        },
        {
          "code": "9.01",
          "label": "Financial Statements and Exhibits",
          "category": "exhibits",
          "base_score": 5,
          "routine": true
        }
      ],
      "is_routine": true,
      "data_quality": "ok",
      "summary_signals": [
        "Item 2.02 — Quarterly or annual results (earnings) released — check revenue, EPS and guidance.",
        "Item 9.01 — Financial statements and exhibits filed — routine companion item."
      ],
      "score_breakdown": {
        "formula": "min(100, round(top_item_base_score + 0.15 * sum(other non-routine item base scores >= 40)))",
        "top_item_code": "2.02",
        "top_item_score": 50.0,
        "secondary_item_codes": [],
        "secondary_points": 0.0,
        "raw_total": 50.0,
        "final_score": 50,
        "score_capped": false
      }
    },
    {
      "accession_number": "0000320193-26-000011",
      "form": "8-K",
      "is_amendment": false,
      "filing_date": "2026-04-30",
      "report_date": "2026-04-30",
      "acceptance_datetime": "2026-04-30T20:30:41.000Z",
      "items_raw": "2.02,9.01",
      "item_codes": [
        "2.02",
        "9.01"
      ],
      "primary_document": "aapl-20260430.htm",
      "filing_url": "https://www.sec.gov/Archives/edgar/data/320193/000032019326000011/0000320193-26-000011-index.htm",
      "document_url": "https://www.sec.gov/Archives/edgar/data/320193/000032019326000011/aapl-20260430.htm",
      "event_severity_score": 50,
      "alert_level": "medium",
      "primary_category": "earnings",
      "categories": [
        "earnings",
        "exhibits"
      ],
      "item_details": [
        {
          "code": "2.02",
          "label": "Results of Operations and Financial Condition",
          "category": "earnings",
          "base_score": 50,
          "routine": true
        },
        {
          "code": "9.01",
          "label": "Financial Statements and Exhibits",
          "category": "exhibits",
          "base_score": 5,
          "routine": true
        }
      ],
      "is_routine": true,
      "data_quality": "ok",
      "summary_signals": [
        "Item 2.02 — Quarterly or annual results (earnings) released — check revenue, EPS and guidance.",
        "Item 9.01 — Financial statements and exhibits filed — routine companion item."
      ],
      "score_breakdown": {
        "formula": "min(100, round(top_item_base_score + 0.15 * sum(other non-routine item base scores >= 40)))",
        "top_item_code": "2.02",
        "top_item_score": 50.0,
        "secondary_item_codes": [],
        "secondary_points": 0.0,
        "raw_total": 50.0,
        "final_score": 50,
        "score_capped": false
      }
    }
  ],
  "evidence": {
    "sources_checked": [
      "sec_edgar_submissions"
    ],
    "sources_failed": [],
    "source_errors": {},
    "partial": false,
    "resolved_by": "ticker",
    "tickers_requests": 1,
    "submissions_requests": 1,
    "efts_requests": 0,
    "filings_scope": "filings.recent",
    "filings_in_scope": 1001,
    "8k_filings_in_scope": 104,
    "oldest_filing_date_in_scope": "2015-10-27",
    "8k_filings_in_window": 19,
    "window_covers_scope": true
  },
  "disclaimer": "Informational event-signal scoring derived from SEC EDGAR Form 8-K metadata (item codes) only — not investment, legal or accounting advice, and not a review of the filing text. Verify against the linked SEC filing before acting. Independent tool, not affiliated with or endorsed by the U.S. Securities and Exchange Commission."
}
```

All matched events in the window (from the same company scan, `limit=100`):

| Filing date | Form | Company / Ticker | Items | Category | Score | Alert |
| --- | --- | --- | --- | --- | --- | --- |
| 2026-11-09 | 8-K | — | 8.01, 9.01 | other_events | 25 | low |
| 2026-11-02 | 8-K | — | 2.02, 9.01 | earnings | 50 | medium |
| 2026-09-01 | 8-K/A | — | 5.02 | leadership_change | 62 | high |
| 2026-07-30 | 8-K | — | 2.02, 9.01 | earnings | 50 | medium |
| 2026-04-30 | 8-K | — | 2.02, 9.01 | earnings | 50 | medium |
| 2026-04-20 | 8-K | — | 5.02 | leadership_change | 62 | high |
| 2026-02-24 | 8-K | — | 5.07, 9.01 | shareholder_vote | 20 | low |
| 2026-01-29 | 8-K | — | 2.02, 9.01 | earnings | 50 | medium |
| 2026-01-02 | 8-K | — | 5.02 | leadership_change | 62 | high |
| 2025-12-05 | 8-K | — | 5.02 | leadership_change | 62 | high |
| 2025-10-30 | 8-K | — | 2.02, 9.01 | earnings | 50 | medium |
| 2025-07-31 | 8-K | — | 2.02, 9.01 | earnings | 50 | medium |
| 2025-07-25 | 8-K | — | 5.02 | leadership_change | 62 | high |
| 2025-07-09 | 8-K | — | 5.02 | leadership_change | 62 | high |
| 2025-05-12 | 8-K | — | 8.01, 9.01 | other_events | 25 | low |
| 2025-05-01 | 8-K | — | 2.02, 9.01 | earnings | 50 | medium |
| 2025-02-25 | 8-K | — | 5.07 | shareholder_vote | 20 | low |
| 2025-01-30 | 8-K | — | 2.02, 9.01 | earnings | 50 | medium |
| 2025-01-03 | 8-K | — | 5.02 | leadership_change | 62 | high |

## 3. POST /v1/company-events — United Natural Foods (CIK 1020859), Item 1.05 cyber incident only, 1825 days

```bash
curl -X POST "$BASE_URL/v1/company-events" -H "Content-Type: application/json" \
  -d '{"cik": "1020859", "days": 1825, "item_codes": ["1.05"]}'
```

Result: `event_severity_score` **92** · `alert_level` **critical** · `primary_category` **cyber_incident** · `items` **1.05,7.01** · `filing_date` **2025-06-26** · `company_risk_score` **92**

```json
{
  "api_version": "1.0.0",
  "service": "sec-8k-signal-api",
  "endpoint": "company_events",
  "request_id": "05ac8167480b",
  "generated_at": "2026-12-22T23:41:59Z",
  "query": {
    "ticker": "UNFI",
    "cik": "0001020859",
    "days": 1825,
    "item_codes": [
      "1.05"
    ],
    "min_severity_score": 0,
    "include_routine": true,
    "include_amendments": true,
    "sort": "date_desc",
    "limit": 25,
    "as_of": "2026-12-22",
    "window_start": "2021-12-23",
    "window_end": "2026-12-22"
  },
  "company": {
    "cik": "0001020859",
    "cik_int": 1020859,
    "name": "UNITED NATURAL FOODS INC",
    "ticker": "UNFI",
    "tickers": [
      "UNFI"
    ],
    "exchanges": [
      "NYSE"
    ],
    "sic": "5141",
    "sic_description": "Wholesale-Groceries, General Line",
    "fiscal_year_end": "0731",
    "category": "Large accelerated filer",
    "state_of_incorporation": "DE",
    "website": ""
  },
  "summary": {
    "8k_filings_matched": 1,
    "non_routine_event_count": 1,
    "routine_event_count": 0,
    "material_event_count": 1,
    "max_event_severity_score": 92,
    "max_event_alert_level": "critical",
    "company_risk_score": 92,
    "alert_level": "critical",
    "company_risk_breakdown": {
      "top_non_routine_event_score": 92,
      "additional_non_routine_events_ge_50": 0,
      "repeat_bonus_per_event": 2,
      "repeat_bonus_cap": 10,
      "repeat_bonus": 0,
      "raw_total": 92.0,
      "final_score": 92,
      "score_capped": false
    },
    "category_counts": {
      "cyber_incident": 1
    },
    "item_counts": {
      "1.05": 1,
      "7.01": 1
    },
    "latest_material_event": {
      "accession_number": "0001020859-25-000036",
      "filing_date": "2025-06-26",
      "form": "8-K",
      "item_codes": [
        "1.05",
        "7.01"
      ],
      "primary_category": "cyber_incident",
      "event_severity_score": 92,
      "alert_level": "critical",
      "filing_url": "https://www.sec.gov/Archives/edgar/data/1020859/000102085925000036/0001020859-25-000036-index.htm"
    },
    "summary_signals": [
      "1 Form 8-K filing(s) matched in the 1825-day window ending 2026-12-22 (1 non-routine, 1 material ≥40); highest event severity 92 (critical).",
      "Company risk score 92 (critical) from 1 non-routine 8-K event(s); routine earnings/exhibit filings excluded.",
      "2025-06-26 · Item 1.05, 7.01 · cyber_incident — severity 92 (critical)."
    ],
    "events_returned": 1,
    "events_truncated": false
  },
  "events": [
    {
      "accession_number": "0001020859-25-000036",
      "form": "8-K",
      "is_amendment": false,
      "filing_date": "2025-06-26",
      "report_date": "2025-06-21",
      "acceptance_datetime": "2025-06-26T20:46:51.000Z",
      "items_raw": "1.05,7.01",
      "item_codes": [
        "1.05",
        "7.01"
      ],
      "primary_document": "unfi-20250621.htm",
      "filing_url": "https://www.sec.gov/Archives/edgar/data/1020859/000102085925000036/0001020859-25-000036-index.htm",
      "document_url": "https://www.sec.gov/Archives/edgar/data/1020859/000102085925000036/unfi-20250621.htm",
      "event_severity_score": 92,
      "alert_level": "critical",
      "primary_category": "cyber_incident",
      "categories": [
        "cyber_incident",
        "regulation_fd"
      ],
      "item_details": [
        {
          "code": "1.05",
          "label": "Material Cybersecurity Incidents",
          "category": "cyber_incident",
          "base_score": 92,
          "routine": false
        },
        {
          "code": "7.01",
          "label": "Regulation FD Disclosure",
          "category": "regulation_fd",
          "base_score": 25,
          "routine": true
        }
      ],
      "is_routine": false,
      "data_quality": "ok",
      "summary_signals": [
        "Item 1.05 — Material cybersecurity incident disclosed — assess breach scope, data exposure and incident-response status.",
        "Item 7.01 — Regulation FD disclosure — voluntary public disclosure."
      ],
      "score_breakdown": {
        "formula": "min(100, round(top_item_base_score + 0.15 * sum(other non-routine item base scores >= 40)))",
        "top_item_code": "1.05",
        "top_item_score": 92.0,
        "secondary_item_codes": [],
        "secondary_points": 0.0,
        "raw_total": 92.0,
        "final_score": 92,
        "score_capped": false
      }
    }
  ],
  "evidence": {
    "sources_checked": [
      "sec_edgar_submissions"
    ],
    "sources_failed": [],
    "source_errors": {},
    "partial": false,
    "resolved_by": "cik",
    "tickers_requests": 0,
    "submissions_requests": 1,
    "efts_requests": 0,
    "filings_scope": "filings.recent",
    "filings_in_scope": 1008,
    "8k_filings_in_scope": 143,
    "oldest_filing_date_in_scope": "2014-12-04",
    "8k_filings_in_window": 55,
    "window_covers_scope": true
  },
  "disclaimer": "Informational event-signal scoring derived from SEC EDGAR Form 8-K metadata (item codes) only — not investment, legal or accounting advice, and not a review of the filing text. Verify against the linked SEC filing before acting. Independent tool, not affiliated with or endorsed by the U.S. Securities and Exchange Commission."
}
```

## 4. POST /v1/cyber-incidents — market-wide Item 1.05 scan, last 90 days, limit 10

```bash
curl -X POST "$BASE_URL/v1/cyber-incidents" -H "Content-Type: application/json" \
  -d '{"days": 90, "limit": 10}'
```

Result: EDGAR full-text matches `9` · hits scanned `9` · `events_matched` **4** from **4** companies · `max_event_severity_score` **92** (critical)

| Company | Ticker | Filing date | Items | Score | Alert | Filing |
| --- | --- | --- | --- | --- | --- | --- |
| INTERNATIONAL BANCSHARES CORP | IBOC | 2026-12-08 | 1.05 | 92 | critical | [SEC filing](https://www.sec.gov/Archives/edgar/data/315709/000110465926135614/0001104659-26-135614-index.htm) |
| AGCO CORP /DE | AGCO | 2026-12-07 | 1.05 | 92 | critical | [SEC filing](https://www.sec.gov/Archives/edgar/data/880266/000110465926135257/0001104659-26-135257-index.htm) |
| Park Dental Partners, Inc. | PARK | 2026-10-13 | 1.05 | 92 | critical | [SEC filing](https://www.sec.gov/Archives/edgar/data/2069604/000110465926115541/0001104659-26-115541-index.htm) |
| Astrana Health, Inc. | ASTH | 2026-09-23 | 1.05 | 92 | critical | [SEC filing](https://www.sec.gov/Archives/edgar/data/1083446/000110465926109813/0001104659-26-109813-index.htm) |

Response (full JSON):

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
      },
      {
        "cik": "0000880266",
        "company_name": "AGCO CORP /DE",
        "ticker": "AGCO",
        "event_count": 1,
        "max_event_severity_score": 92,
        "latest_filing_date": "2026-12-07"
      },
      {
        "cik": "0002069604",
        "company_name": "Park Dental Partners, Inc.",
        "ticker": "PARK",
        "event_count": 1,
        "max_event_severity_score": 92,
        "latest_filing_date": "2026-10-13"
      },
      {
        "cik": "0001083446",
        "company_name": "Astrana Health, Inc.",
        "ticker": "ASTH",
        "event_count": 1,
        "max_event_severity_score": 92,
        "latest_filing_date": "2026-09-23"
      }
    ],
    "summary_signals": [
      "4 Item 1.05 Form 8-K filing(s) from 4 company(ies) in the 90-day window ending 2026-12-22; highest event severity 92 (critical).",
      "2026-12-08 · INTERNATIONAL BANCSHARES CORP (IBOC) · Item 1.05 — severity 92 (critical).",
      "2026-12-07 · AGCO CORP /DE (AGCO) · Item 1.05 — severity 92 (critical).",
      "2026-10-13 · Park Dental Partners, Inc. (PARK) · Item 1.05 — severity 92 (critical)."
    ]
  },
  "events": [
    {
      "cik": "0000315709",
      "company_name": "INTERNATIONAL BANCSHARES CORP",
      "ticker": "IBOC",
      "tickers": [
        "IBOC"
      ],
      "sic": "6022",
      "sic_description": null,
      "location": "Laredo, TX",
      "accession_number": "0001104659-26-135614",
      "form": "8-K",
      "is_amendment": false,
      "filing_date": "2026-12-08",
      "report_date": "2026-12-02",
      "acceptance_datetime": null,
      "items_raw": "1.05",
      "item_codes": [
        "1.05"
      ],
      "primary_document": "iboc-20261202x8k.htm",
      "filing_url": "https://www.sec.gov/Archives/edgar/data/315709/000110465926135614/0001104659-26-135614-index.htm",
      "document_url": "https://www.sec.gov/Archives/edgar/data/315709/000110465926135614/iboc-20261202x8k.htm",
      "event_severity_score": 92,
      "alert_level": "critical",
      "primary_category": "cyber_incident",
      "categories": [
        "cyber_incident"
      ],
      "item_details": [
        {
          "code": "1.05",
          "label": "Material Cybersecurity Incidents",
          "category": "cyber_incident",
          "base_score": 92,
          "routine": false
        }
      ],
      "is_routine": false,
      "data_quality": "ok",
      "summary_signals": [
        "Item 1.05 — Material cybersecurity incident disclosed — assess breach scope, data exposure and incident-response status."
      ],
      "score_breakdown": {
        "formula": "min(100, round(top_item_base_score + 0.15 * sum(other non-routine item base scores >= 40)))",
        "top_item_code": "1.05",
        "top_item_score": 92.0,
        "secondary_item_codes": [],
        "secondary_points": 0.0,
        "raw_total": 92.0,
        "final_score": 92,
        "score_capped": false
      }
    },
    {
      "cik": "0000880266",
      "company_name": "AGCO CORP /DE",
      "ticker": "AGCO",
      "tickers": [
        "AGCO"
      ],
      "sic": "3523",
      "sic_description": null,
      "location": "Duluth, GA",
      "accession_number": "0001104659-26-135257",
      "form": "8-K",
      "is_amendment": false,
      "filing_date": "2026-12-07",
      "report_date": "2026-12-06",
      "acceptance_datetime": null,
      "items_raw": "1.05",
      "item_codes": [
        "1.05"
      ],
      "primary_document": "agco-20261206x8k.htm",
      "filing_url": "https://www.sec.gov/Archives/edgar/data/880266/000110465926135257/0001104659-26-135257-index.htm",
      "document_url": "https://www.sec.gov/Archives/edgar/data/880266/000110465926135257/agco-20261206x8k.htm",
      "event_severity_score": 92,
      "alert_level": "critical",
      "primary_category": "cyber_incident",
      "categories": [
        "cyber_incident"
      ],
      "item_details": [
        {
          "code": "1.05",
          "label": "Material Cybersecurity Incidents",
          "category": "cyber_incident",
          "base_score": 92,
          "routine": false
        }
      ],
      "is_routine": false,
      "data_quality": "ok",
      "summary_signals": [
        "Item 1.05 — Material cybersecurity incident disclosed — assess breach scope, data exposure and incident-response status."
      ],
      "score_breakdown": {
        "formula": "min(100, round(top_item_base_score + 0.15 * sum(other non-routine item base scores >= 40)))",
        "top_item_code": "1.05",
        "top_item_score": 92.0,
        "secondary_item_codes": [],
        "secondary_points": 0.0,
        "raw_total": 92.0,
        "final_score": 92,
        "score_capped": false
      }
    },
    {
      "cik": "0002069604",
      "company_name": "Park Dental Partners, Inc.",
      "ticker": "PARK",
      "tickers": [
        "PARK"
      ],
      "sic": "8090",
      "sic_description": null,
      "location": "Roseville, MN",
      "accession_number": "0001104659-26-115541",
      "form": "8-K",
      "is_amendment": false,
      "filing_date": "2026-10-13",
      "report_date": "2026-10-07",
      "acceptance_datetime": null,
      "items_raw": "1.05",
      "item_codes": [
        "1.05"
      ],
      "primary_document": "park-20261007x8k.htm",
      "filing_url": "https://www.sec.gov/Archives/edgar/data/2069604/000110465926115541/0001104659-26-115541-index.htm",
      "document_url": "https://www.sec.gov/Archives/edgar/data/2069604/000110465926115541/park-20261007x8k.htm",
      "event_severity_score": 92,
      "alert_level": "critical",
      "primary_category": "cyber_incident",
      "categories": [
        "cyber_incident"
      ],
      "item_details": [
        {
          "code": "1.05",
          "label": "Material Cybersecurity Incidents",
          "category": "cyber_incident",
          "base_score": 92,
          "routine": false
        }
      ],
      "is_routine": false,
      "data_quality": "ok",
      "summary_signals": [
        "Item 1.05 — Material cybersecurity incident disclosed — assess breach scope, data exposure and incident-response status."
      ],
      "score_breakdown": {
        "formula": "min(100, round(top_item_base_score + 0.15 * sum(other non-routine item base scores >= 40)))",
        "top_item_code": "1.05",
        "top_item_score": 92.0,
        "secondary_item_codes": [],
        "secondary_points": 0.0,
        "raw_total": 92.0,
        "final_score": 92,
        "score_capped": false
      }
    },
    {
      "cik": "0001083446",
      "company_name": "Astrana Health, Inc.",
      "ticker": "ASTH",
      "tickers": [
        "ASTH"
      ],
      "sic": "8742",
      "sic_description": null,
      "location": "Alhambra, CA",
      "accession_number": "0001104659-26-109813",
      "form": "8-K",
      "is_amendment": false,
      "filing_date": "2026-09-23",
      "report_date": "2026-09-22",
      "acceptance_datetime": null,
      "items_raw": "1.05",
      "item_codes": [
        "1.05"
      ],
      "primary_document": "asth-20260922x8k.htm",
      "filing_url": "https://www.sec.gov/Archives/edgar/data/1083446/000110465926109813/0001104659-26-109813-index.htm",
      "document_url": "https://www.sec.gov/Archives/edgar/data/1083446/000110465926109813/asth-20260922x8k.htm",
      "event_severity_score": 92,
      "alert_level": "critical",
      "primary_category": "cyber_incident",
      "categories": [
        "cyber_incident"
      ],
      "item_details": [
        {
          "code": "1.05",
          "label": "Material Cybersecurity Incidents",
          "category": "cyber_incident",
          "base_score": 92,
          "routine": false
        }
      ],
      "is_routine": false,
      "data_quality": "ok",
      "summary_signals": [
        "Item 1.05 — Material cybersecurity incident disclosed — assess breach scope, data exposure and incident-response status."
      ],
      "score_breakdown": {
        "formula": "min(100, round(top_item_base_score + 0.15 * sum(other non-routine item base scores >= 40)))",
        "top_item_code": "1.05",
        "top_item_score": 92.0,
        "secondary_item_codes": [],
        "secondary_points": 0.0,
        "raw_total": 92.0,
        "final_score": 92,
        "score_capped": false
      }
    }
  ],
  "events_truncated": false,
  "evidence": {
    "sources_checked": [
      "sec_edgar_full_text_search"
    ],
    "sources_failed": [],
    "source_errors": {},
    "partial": false,
    "tickers_requests": 0,
    "submissions_requests": 0,
    "efts_requests": 1,
    "efts_query": "\"Item 1.05\"",
    "efts_forms": "8-K",
    "efts_page_size": 100,
    "efts_max_pages": 5,
    "efts_total_matches": 9,
    "efts_hits_scanned": 9,
    "efts_pages_scanned": 1,
    "search_truncated": false
  },
  "disclaimer": "Informational event-signal scoring derived from SEC EDGAR Form 8-K metadata (item codes) only — not investment, legal or accounting advice, and not a review of the filing text. Verify against the linked SEC filing before acting. Independent tool, not affiliated with or endorsed by the U.S. Securities and Exchange Commission."
}
```

## 5. POST /v1/cyber-incidents — company-scoped (UNFI), last 730 days

```bash
curl -X POST "$BASE_URL/v1/cyber-incidents" -H "Content-Type: application/json" \
  -d '{"ticker": "UNFI", "days": 730}'
```

Summary: `{
  "source_mode": "company_filings",
  "total_matches": 1,
  "hits_scanned": 1,
  "search_truncated": false,
  "pages_scanned": null,
  "events_matched": 1,
  "events_returned": 1,
  "events_truncated": false,
  "companies_affected": 1,
  "max_event_severity_score": 92,
  "alert_level": "critical",
  "top_companies": [
    {
      "cik": "0001020859",
      "company_name": "UNITED NATURAL FOODS INC",
      "ticker": "UNFI",
      "event_count": 1,
      "max_event_severity_score": 92,
      "latest_filing_date": "2025-06-26"
    }
  ],
  "summary_signals": [
    "1 Item 1.05 Form 8-K filing(s) from 1 company(ies) in the 730-day window ending 2026-12-22; highest event severity 92 (critical).",
    "2025-06-26 · UNITED NATURAL FOODS INC (UNFI) · Item 1.05, 7.01 — severity 92 (critical)."
  ]
}`

Response (full JSON):

```json
{
  "api_version": "1.0.0",
  "service": "sec-8k-signal-api",
  "endpoint": "cyber_incidents",
  "request_id": "d184f114837b",
  "generated_at": "2026-12-22T23:42:00Z",
  "query": {
    "ticker": "UNFI",
    "cik": "0001020859",
    "item_code": "1.05",
    "scope": "company",
    "days": 730,
    "min_severity_score": 0,
    "include_amendments": true,
    "sort": "date_desc",
    "limit": 25,
    "as_of": "2026-12-22",
    "window_start": "2024-12-22",
    "window_end": "2026-12-22"
  },
  "company": {
    "cik": "0001020859",
    "cik_int": 1020859,
    "name": "UNITED NATURAL FOODS INC",
    "ticker": "UNFI",
    "tickers": [
      "UNFI"
    ],
    "exchanges": [
      "NYSE"
    ],
    "sic": "5141",
    "sic_description": "Wholesale-Groceries, General Line",
    "fiscal_year_end": "0731",
    "category": "Large accelerated filer",
    "state_of_incorporation": "DE",
    "website": ""
  },
  "summary": {
    "source_mode": "company_filings",
    "total_matches": 1,
    "hits_scanned": 1,
    "search_truncated": false,
    "pages_scanned": null,
    "events_matched": 1,
    "events_returned": 1,
    "events_truncated": false,
    "companies_affected": 1,
    "max_event_severity_score": 92,
    "alert_level": "critical",
    "top_companies": [
      {
        "cik": "0001020859",
        "company_name": "UNITED NATURAL FOODS INC",
        "ticker": "UNFI",
        "event_count": 1,
        "max_event_severity_score": 92,
        "latest_filing_date": "2025-06-26"
      }
    ],
    "summary_signals": [
      "1 Item 1.05 Form 8-K filing(s) from 1 company(ies) in the 730-day window ending 2026-12-22; highest event severity 92 (critical).",
      "2025-06-26 · UNITED NATURAL FOODS INC (UNFI) · Item 1.05, 7.01 — severity 92 (critical)."
    ]
  },
  "events": [
    {
      "cik": "0001020859",
      "company_name": "UNITED NATURAL FOODS INC",
      "ticker": "UNFI",
      "tickers": [
        "UNFI"
      ],
      "sic": "5141",
      "sic_description": "Wholesale-Groceries, General Line",
      "location": null,
      "accession_number": "0001020859-25-000036",
      "form": "8-K",
      "is_amendment": false,
      "filing_date": "2025-06-26",
      "report_date": "2025-06-21",
      "acceptance_datetime": "2025-06-26T20:46:51.000Z",
      "items_raw": "1.05,7.01",
      "item_codes": [
        "1.05",
        "7.01"
      ],
      "primary_document": "unfi-20250621.htm",
      "filing_url": "https://www.sec.gov/Archives/edgar/data/1020859/000102085925000036/0001020859-25-000036-index.htm",
      "document_url": "https://www.sec.gov/Archives/edgar/data/1020859/000102085925000036/unfi-20250621.htm",
      "event_severity_score": 92,
      "alert_level": "critical",
      "primary_category": "cyber_incident",
      "categories": [
        "cyber_incident",
        "regulation_fd"
      ],
      "item_details": [
        {
          "code": "1.05",
          "label": "Material Cybersecurity Incidents",
          "category": "cyber_incident",
          "base_score": 92,
          "routine": false
        },
        {
          "code": "7.01",
          "label": "Regulation FD Disclosure",
          "category": "regulation_fd",
          "base_score": 25,
          "routine": true
        }
      ],
      "is_routine": false,
      "data_quality": "ok",
      "summary_signals": [
        "Item 1.05 — Material cybersecurity incident disclosed — assess breach scope, data exposure and incident-response status.",
        "Item 7.01 — Regulation FD disclosure — voluntary public disclosure."
      ],
      "score_breakdown": {
        "formula": "min(100, round(top_item_base_score + 0.15 * sum(other non-routine item base scores >= 40)))",
        "top_item_code": "1.05",
        "top_item_score": 92.0,
        "secondary_item_codes": [],
        "secondary_points": 0.0,
        "raw_total": 92.0,
        "final_score": 92,
        "score_capped": false
      }
    }
  ],
  "events_truncated": false,
  "evidence": {
    "sources_checked": [
      "sec_edgar_submissions"
    ],
    "sources_failed": [],
    "source_errors": {},
    "partial": false,
    "resolved_by": "ticker",
    "tickers_requests": 0,
    "submissions_requests": 0,
    "efts_requests": 0,
    "filings_scope": "filings.recent",
    "filings_in_scope": 1008,
    "8k_filings_in_scope": 143,
    "oldest_filing_date_in_scope": "2014-12-04",
    "8k_filings_in_window": 24,
    "window_covers_scope": true
  },
  "disclaimer": "Informational event-signal scoring derived from SEC EDGAR Form 8-K metadata (item codes) only — not investment, legal or accounting advice, and not a review of the filing text. Verify against the linked SEC filing before acting. Independent tool, not affiliated with or endorsed by the U.S. Securities and Exchange Commission."
}
```

## 6. POST /v1/executive-changes — market-wide Item 5.02 scan, last 7 days, limit 5

```bash
curl -X POST "$BASE_URL/v1/executive-changes" -H "Content-Type: application/json" \
  -d '{"days": 7, "limit": 5}'
```

Result: EDGAR full-text matches `319` · hits scanned `319` (`search_truncated` **False**, pages **4**) · `events_matched` **317** from **307** companies · `max_event_severity_score` **100** (critical)

| Filing date | Form | Company / Ticker | Items | Category | Score | Alert |
| --- | --- | --- | --- | --- | --- | --- |
| 2026-12-22 | 8-K | IIOT-OXYS, Inc. (ITOX) | 5.02 | leadership_change | 62 | high |
| 2026-12-22 | 8-K | TOMI Environmental Solutions, Inc. (TOMZ) | 5.02, 5.07, 9.01 | leadership_change | 62 | high |
| 2026-12-22 | 8-K | Wingstop Inc. (WING) | 5.02 | leadership_change | 62 | high |
| 2026-12-22 | 8-K | Texas Roadhouse, Inc. (TXRH) | 5.02, 9.01 | leadership_change | 62 | high |
| 2026-12-22 | 8-K | NEOGENOMICS INC (NEO) | 5.02, 9.01 | leadership_change | 62 | high |

Response (full JSON for `limit=5`):

```json
{
  "api_version": "1.0.0",
  "service": "sec-8k-signal-api",
  "endpoint": "executive_changes",
  "request_id": "2345eec353b2",
  "generated_at": "2026-12-22T23:42:03Z",
  "query": {
    "ticker": null,
    "cik": null,
    "item_code": "5.02",
    "scope": "market",
    "days": 7,
    "min_severity_score": 0,
    "include_amendments": true,
    "sort": "date_desc",
    "limit": 5,
    "as_of": "2026-12-22",
    "window_start": "2026-12-15",
    "window_end": "2026-12-22"
  },
  "company": null,
  "summary": {
    "source_mode": "edgar_full_text_search",
    "total_matches": 319,
    "hits_scanned": 319,
    "search_truncated": false,
    "pages_scanned": 4,
    "events_matched": 317,
    "events_returned": 5,
    "events_truncated": true,
    "companies_affected": 307,
    "max_event_severity_score": 100,
    "alert_level": "critical",
    "top_companies": [
      {
        "cik": "0001477960",
        "company_name": "LataMed AI Corp.",
        "ticker": "LMED",
        "event_count": 1,
        "max_event_severity_score": 100,
        "latest_filing_date": "2026-12-22"
      },
      {
        "cik": "0001782303",
        "company_name": "Serapha Bio, Inc.",
        "ticker": "BOLD",
        "event_count": 1,
        "max_event_severity_score": 100,
        "latest_filing_date": "2026-12-22"
      },
      {
        "cik": "0001571776",
        "company_name": "Cherry Hill Mortgage Investment Corp",
        "ticker": "CHMI",
        "event_count": 1,
        "max_event_severity_score": 100,
        "latest_filing_date": "2026-12-21"
      },
      {
        "cik": "0001089819",
        "company_name": "Cleco Corporate Holdings LLC  (CIK 0001089819)",
        "ticker": null,
        "event_count": 1,
        "max_event_severity_score": 100,
        "latest_filing_date": "2026-12-21"
      },
      {
        "cik": "0001679628",
        "company_name": "JUPITER NEUROSCIENCES, INC.",
        "ticker": "JUNS",
        "event_count": 1,
        "max_event_severity_score": 100,
        "latest_filing_date": "2026-12-18"
      },
      {
        "cik": "0001680581",
        "company_name": "Fulcrum Therapeutics, Inc.",
        "ticker": "FULC",
        "event_count": 1,
        "max_event_severity_score": 100,
        "latest_filing_date": "2026-12-18"
      },
      {
        "cik": "0001278021",
        "company_name": "MARKETAXESS HOLDINGS INC",
        "ticker": "MKTX",
        "event_count": 1,
        "max_event_severity_score": 100,
        "latest_filing_date": "2026-12-18"
      },
      {
        "cik": "0001720893",
        "company_name": "BX Liquidation, Inc.",
        "ticker": "BTAIQ",
        "event_count": 1,
        "max_event_severity_score": 100,
        "latest_filing_date": "2026-12-18"
      },
      {
        "cik": "0001385818",
        "company_name": "AYTU BIOPHARMA, INC",
        "ticker": "AYTU",
        "event_count": 1,
        "max_event_severity_score": 100,
        "latest_filing_date": "2026-12-17"
      },
      {
        "cik": "0001849635",
        "company_name": "Trump Media & Technology Group Corp.",
        "ticker": "DJT",
        "event_count": 1,
        "max_event_severity_score": 100,
        "latest_filing_date": "2026-12-17"
      }
    ],
    "summary_signals": [
      "317 Item 5.02 Form 8-K filing(s) from 307 company(ies) in the 7-day window ending 2026-12-22; highest event severity 100 (critical).",
      "2026-12-22 · LataMed AI Corp. (LMED) · Item 1.01, 3.02, 3.03, 5.01, 5.02, 5.03, 9.01 — severity 100 (critical).",
      "2026-12-22 · Serapha Bio, Inc. (BOLD) · Item 1.01, 1.02, 2.01, 2.02, 3.02, 3.03, 5.01, 5.02, 5.03, 5.05, 7.01, 9.01 — severity 100 (critical).",
      "2026-12-21 · Cherry Hill Mortgage Investment Corp (CHMI) · Item 2.01, 3.01, 3.03, 5.01, 5.02, 5.03, 9.01 — severity 100 (critical)."
    ]
  },
  "events": [
    {
      "cik": "0001290658",
      "company_name": "IIOT-OXYS, Inc.",
      "ticker": "ITOX",
      "tickers": [
        "ITOX"
      ],
      "sic": "7372",
      "sic_description": null,
      "location": "Cambridge, MA",
      "accession_number": "0001683168-26-009730",
      "form": "8-K",
      "is_amendment": false,
      "filing_date": "2026-12-22",
      "report_date": "2026-12-16",
      "acceptance_datetime": null,
      "items_raw": "5.02",
      "item_codes": [
        "5.02"
      ],
      "primary_document": "iiot_8k.htm",
      "filing_url": "https://www.sec.gov/Archives/edgar/data/1290658/000168316826009730/0001683168-26-009730-index.htm",
      "document_url": "https://www.sec.gov/Archives/edgar/data/1290658/000168316826009730/iiot_8k.htm",
      "event_severity_score": 62,
      "alert_level": "high",
      "primary_category": "leadership_change",
      "categories": [
        "leadership_change"
      ],
      "item_details": [
        {
          "code": "5.02",
          "label": "Departure/Election/Appointment of Directors or Certain Officers",
          "category": "leadership_change",
          "base_score": 62,
          "routine": false
        }
      ],
      "is_routine": false,
      "data_quality": "ok",
      "summary_signals": [
        "Item 5.02 — Director or officer departure, election or appointment — leadership and compensation change."
      ],
      "score_breakdown": {
        "formula": "min(100, round(top_item_base_score + 0.15 * sum(other non-routine item base scores >= 40)))",
        "top_item_code": "5.02",
        "top_item_score": 62.0,
        "secondary_item_codes": [],
        "secondary_points": 0.0,
        "raw_total": 62.0,
        "final_score": 62,
        "score_capped": false
      }
    },
    {
      "cik": "0000314227",
      "company_name": "TOMI Environmental Solutions, Inc.",
      "ticker": "TOMZ",
      "tickers": [
        "TOMZ"
      ],
      "sic": "2860",
      "sic_description": null,
      "location": "Frederick, MD",
      "accession_number": "0001654954-26-010786",
      "form": "8-K",
      "is_amendment": false,
      "filing_date": "2026-12-22",
      "report_date": "2026-12-18",
      "acceptance_datetime": null,
      "items_raw": "5.02,5.07,9.01",
      "item_codes": [
        "5.02",
        "5.07",
        "9.01"
      ],
      "primary_document": "tomz_8k.htm",
      "filing_url": "https://www.sec.gov/Archives/edgar/data/314227/000165495426010786/0001654954-26-010786-index.htm",
      "document_url": "https://www.sec.gov/Archives/edgar/data/314227/000165495426010786/tomz_8k.htm",
      "event_severity_score": 62,
      "alert_level": "high",
      "primary_category": "leadership_change",
      "categories": [
        "leadership_change",
        "shareholder_vote",
        "exhibits"
      ],
      "item_details": [
        {
          "code": "5.02",
          "label": "Departure/Election/Appointment of Directors or Certain Officers",
          "category": "leadership_change",
          "base_score": 62,
          "routine": false
        },
        {
          "code": "5.07",
          "label": "Submission of Matters to a Vote of Security Holders",
          "category": "shareholder_vote",
          "base_score": 20,
          "routine": true
        },
        {
          "code": "9.01",
          "label": "Financial Statements and Exhibits",
          "category": "exhibits",
          "base_score": 5,
          "routine": true
        }
      ],
      "is_routine": false,
      "data_quality": "ok",
      "summary_signals": [
        "Item 5.02 — Director or officer departure, election or appointment — leadership and compensation change.",
        "Item 5.07 — Shareholder vote results — routine annual or special meeting outcome.",
        "Item 9.01 — Financial statements and exhibits filed — routine companion item."
      ],
      "score_breakdown": {
        "formula": "min(100, round(top_item_base_score + 0.15 * sum(other non-routine item base scores >= 40)))",
        "top_item_code": "5.02",
        "top_item_score": 62.0,
        "secondary_item_codes": [],
        "secondary_points": 0.0,
        "raw_total": 62.0,
        "final_score": 62,
        "score_capped": false
      }
    },
    {
      "cik": "0001636222",
      "company_name": "Wingstop Inc.",
      "ticker": "WING",
      "tickers": [
        "WING"
      ],
      "sic": "5812",
      "sic_description": null,
      "location": "Dallas, TX",
      "accession_number": "0001628280-26-080897",
      "form": "8-K",
      "is_amendment": false,
      "filing_date": "2026-12-22",
      "report_date": "2026-12-21",
      "acceptance_datetime": null,
      "items_raw": "5.02",
      "item_codes": [
        "5.02"
      ],
      "primary_document": "wing-20261221.htm",
      "filing_url": "https://www.sec.gov/Archives/edgar/data/1636222/000162828026080897/0001628280-26-080897-index.htm",
      "document_url": "https://www.sec.gov/Archives/edgar/data/1636222/000162828026080897/wing-20261221.htm",
      "event_severity_score": 62,
      "alert_level": "high",
      "primary_category": "leadership_change",
      "categories": [
        "leadership_change"
      ],
      "item_details": [
        {
          "code": "5.02",
          "label": "Departure/Election/Appointment of Directors or Certain Officers",
          "category": "leadership_change",
          "base_score": 62,
          "routine": false
        }
      ],
      "is_routine": false,
      "data_quality": "ok",
      "summary_signals": [
        "Item 5.02 — Director or officer departure, election or appointment — leadership and compensation change."
      ],
      "score_breakdown": {
        "formula": "min(100, round(top_item_base_score + 0.15 * sum(other non-routine item base scores >= 40)))",
        "top_item_code": "5.02",
        "top_item_score": 62.0,
        "secondary_item_codes": [],
        "secondary_points": 0.0,
        "raw_total": 62.0,
        "final_score": 62,
        "score_capped": false
      }
    },
    {
      "cik": "0001289460",
      "company_name": "Texas Roadhouse, Inc.",
      "ticker": "TXRH",
      "tickers": [
        "TXRH"
      ],
      "sic": "5812",
      "sic_description": null,
      "location": "Louisville, KY",
      "accession_number": "0001628280-26-080892",
      "form": "8-K",
      "is_amendment": false,
      "filing_date": "2026-12-22",
      "report_date": "2026-12-21",
      "acceptance_datetime": null,
      "items_raw": "5.02,9.01",
      "item_codes": [
        "5.02",
        "9.01"
      ],
      "primary_document": "txrh-20261221.htm",
      "filing_url": "https://www.sec.gov/Archives/edgar/data/1289460/000162828026080892/0001628280-26-080892-index.htm",
      "document_url": "https://www.sec.gov/Archives/edgar/data/1289460/000162828026080892/txrh-20261221.htm",
      "event_severity_score": 62,
      "alert_level": "high",
      "primary_category": "leadership_change",
      "categories": [
        "leadership_change",
        "exhibits"
      ],
      "item_details": [
        {
          "code": "5.02",
          "label": "Departure/Election/Appointment of Directors or Certain Officers",
          "category": "leadership_change",
          "base_score": 62,
          "routine": false
        },
        {
          "code": "9.01",
          "label": "Financial Statements and Exhibits",
          "category": "exhibits",
          "base_score": 5,
          "routine": true
        }
      ],
      "is_routine": false,
      "data_quality": "ok",
      "summary_signals": [
        "Item 5.02 — Director or officer departure, election or appointment — leadership and compensation change.",
        "Item 9.01 — Financial statements and exhibits filed — routine companion item."
      ],
      "score_breakdown": {
        "formula": "min(100, round(top_item_base_score + 0.15 * sum(other non-routine item base scores >= 40)))",
        "top_item_code": "5.02",
        "top_item_score": 62.0,
        "secondary_item_codes": [],
        "secondary_points": 0.0,
        "raw_total": 62.0,
        "final_score": 62,
        "score_capped": false
      }
    },
    {
      "cik": "0001077183",
      "company_name": "NEOGENOMICS INC",
      "ticker": "NEO",
      "tickers": [
        "NEO"
      ],
      "sic": "8734",
      "sic_description": null,
      "location": "Fort Myers, FL",
      "accession_number": "0001628280-26-080873",
      "form": "8-K",
      "is_amendment": false,
      "filing_date": "2026-12-22",
      "report_date": "2026-12-21",
      "acceptance_datetime": null,
      "items_raw": "5.02,9.01",
      "item_codes": [
        "5.02",
        "9.01"
      ],
      "primary_document": "neo-20261221.htm",
      "filing_url": "https://www.sec.gov/Archives/edgar/data/1077183/000162828026080873/0001628280-26-080873-index.htm",
      "document_url": "https://www.sec.gov/Archives/edgar/data/1077183/000162828026080873/neo-20261221.htm",
      "event_severity_score": 62,
      "alert_level": "high",
      "primary_category": "leadership_change",
      "categories": [
        "leadership_change",
        "exhibits"
      ],
      "item_details": [
        {
          "code": "5.02",
          "label": "Departure/Election/Appointment of Directors or Certain Officers",
          "category": "leadership_change",
          "base_score": 62,
          "routine": false
        },
        {
          "code": "9.01",
          "label": "Financial Statements and Exhibits",
          "category": "exhibits",
          "base_score": 5,
          "routine": true
        }
      ],
      "is_routine": false,
      "data_quality": "ok",
      "summary_signals": [
        "Item 5.02 — Director or officer departure, election or appointment — leadership and compensation change.",
        "Item 9.01 — Financial statements and exhibits filed — routine companion item."
      ],
      "score_breakdown": {
        "formula": "min(100, round(top_item_base_score + 0.15 * sum(other non-routine item base scores >= 40)))",
        "top_item_code": "5.02",
        "top_item_score": 62.0,
        "secondary_item_codes": [],
        "secondary_points": 0.0,
        "raw_total": 62.0,
        "final_score": 62,
        "score_capped": false
      }
    }
  ],
  "events_truncated": true,
  "evidence": {
    "sources_checked": [
      "sec_edgar_full_text_search"
    ],
    "sources_failed": [],
    "source_errors": {},
    "partial": false,
    "tickers_requests": 0,
    "submissions_requests": 0,
    "efts_requests": 4,
    "efts_query": "\"Item 5.02\"",
    "efts_forms": "8-K",
    "efts_page_size": 100,
    "efts_max_pages": 5,
    "efts_total_matches": 319,
    "efts_hits_scanned": 319,
    "efts_pages_scanned": 4,
    "search_truncated": false
  },
  "disclaimer": "Informational event-signal scoring derived from SEC EDGAR Form 8-K metadata (item codes) only — not investment, legal or accounting advice, and not a review of the filing text. Verify against the linked SEC filing before acting. Independent tool, not affiliated with or endorsed by the U.S. Securities and Exchange Commission."
}
```

## 7. POST /v1/executive-changes — company-scoped (AAPL), last 730 days, limit 5

```bash
curl -X POST "$BASE_URL/v1/executive-changes" -H "Content-Type: application/json" \
  -d '{"ticker": "AAPL", "days": 730, "limit": 5}'
```

Summary: `{
  "source_mode": "company_filings",
  "total_matches": 7,
  "hits_scanned": 7,
  "search_truncated": false,
  "pages_scanned": null,
  "events_matched": 7,
  "events_returned": 5,
  "events_truncated": true,
  "companies_affected": 1,
  "max_event_severity_score": 62,
  "alert_level": "high",
  "top_companies": [
    {
      "cik": "0000320193",
      "company_name": "Apple Inc.",
      "ticker": "AAPL",
      "event_count": 7,
      "max_event_severity_score": 62,
      "latest_filing_date": "2026-09-01"
    }
  ],
  "summary_signals": [
    "7 Item 5.02 Form 8-K filing(s) from 1 company(ies) in the 730-day window ending 2026-12-22; highest event severity 62 (high).",
    "2026-09-01 · Apple Inc. (AAPL) · Item 5.02 — severity 62 (high).",
    "2026-04-20 · Apple Inc. (AAPL) · Item 5.02 — severity 62 (high).",
    "2026-01-02 · Apple Inc. (AAPL) · Item 5.02 — severity 62 (high)."
  ]
}`

```json
{
  "api_version": "1.0.0",
  "service": "sec-8k-signal-api",
  "endpoint": "executive_changes",
  "request_id": "0af4cacf258e",
  "generated_at": "2026-12-22T23:42:03Z",
  "query": {
    "ticker": "AAPL",
    "cik": "0000320193",
    "item_code": "5.02",
    "scope": "company",
    "days": 730,
    "min_severity_score": 0,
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
    "tickers": [
      "AAPL"
    ],
    "exchanges": [
      "Nasdaq"
    ],
    "sic": "3571",
    "sic_description": "Electronic Computers",
    "fiscal_year_end": "0925",
    "category": "Large accelerated filer",
    "state_of_incorporation": "CA",
    "website": ""
  },
  "summary": {
    "source_mode": "company_filings",
    "total_matches": 7,
    "hits_scanned": 7,
    "search_truncated": false,
    "pages_scanned": null,
    "events_matched": 7,
    "events_returned": 5,
    "events_truncated": true,
    "companies_affected": 1,
    "max_event_severity_score": 62,
    "alert_level": "high",
    "top_companies": [
      {
        "cik": "0000320193",
        "company_name": "Apple Inc.",
        "ticker": "AAPL",
        "event_count": 7,
        "max_event_severity_score": 62,
        "latest_filing_date": "2026-09-01"
      }
    ],
    "summary_signals": [
      "7 Item 5.02 Form 8-K filing(s) from 1 company(ies) in the 730-day window ending 2026-12-22; highest event severity 62 (high).",
      "2026-09-01 · Apple Inc. (AAPL) · Item 5.02 — severity 62 (high).",
      "2026-04-20 · Apple Inc. (AAPL) · Item 5.02 — severity 62 (high).",
      "2026-01-02 · Apple Inc. (AAPL) · Item 5.02 — severity 62 (high)."
    ]
  },
  "events": [
    {
      "cik": "0000320193",
      "company_name": "Apple Inc.",
      "ticker": "AAPL",
      "tickers": [
        "AAPL"
      ],
      "sic": "3571",
      "sic_description": "Electronic Computers",
      "location": null,
      "accession_number": "0001140361-26-035325",
      "form": "8-K/A",
      "is_amendment": true,
      "filing_date": "2026-09-01",
      "report_date": "2026-04-17",
      "acceptance_datetime": "2026-09-01T20:30:35.000Z",
      "items_raw": "5.02",
      "item_codes": [
        "5.02"
      ],
      "primary_document": "ef20081427_8ka.htm",
      "filing_url": "https://www.sec.gov/Archives/edgar/data/320193/000114036126035325/0001140361-26-035325-index.htm",
      "document_url": "https://www.sec.gov/Archives/edgar/data/320193/000114036126035325/ef20081427_8ka.htm",
      "event_severity_score": 62,
      "alert_level": "high",
      "primary_category": "leadership_change",
      "categories": [
        "leadership_change"
      ],
      "item_details": [
        {
          "code": "5.02",
          "label": "Departure/Election/Appointment of Directors or Certain Officers",
          "category": "leadership_change",
          "base_score": 62,
          "routine": false
        }
      ],
      "is_routine": false,
      "data_quality": "ok",
      "summary_signals": [
        "Item 5.02 — Director or officer departure, election or appointment — leadership and compensation change."
      ],
      "score_breakdown": {
        "formula": "min(100, round(top_item_base_score + 0.15 * sum(other non-routine item base scores >= 40)))",
        "top_item_code": "5.02",
        "top_item_score": 62.0,
        "secondary_item_codes": [],
        "secondary_points": 0.0,
        "raw_total": 62.0,
        "final_score": 62,
        "score_capped": false
      }
    },
    {
      "cik": "0000320193",
      "company_name": "Apple Inc.",
      "ticker": "AAPL",
      "tickers": [
        "AAPL"
      ],
      "sic": "3571",
      "sic_description": "Electronic Computers",
      "location": null,
      "accession_number": "0001140361-26-015711",
      "form": "8-K",
      "is_amendment": false,
      "filing_date": "2026-04-20",
      "report_date": "2026-04-17",
      "acceptance_datetime": "2026-04-20T21:29:51.000Z",
      "items_raw": "5.02",
      "item_codes": [
        "5.02"
      ],
      "primary_document": "ef20071035_8k.htm",
      "filing_url": "https://www.sec.gov/Archives/edgar/data/320193/000114036126015711/0001140361-26-015711-index.htm",
      "document_url": "https://www.sec.gov/Archives/edgar/data/320193/000114036126015711/ef20071035_8k.htm",
      "event_severity_score": 62,
      "alert_level": "high",
      "primary_category": "leadership_change",
      "categories": [
        "leadership_change"
      ],
      "item_details": [
        {
          "code": "5.02",
          "label": "Departure/Election/Appointment of Directors or Certain Officers",
          "category": "leadership_change",
          "base_score": 62,
          "routine": false
        }
      ],
      "is_routine": false,
      "data_quality": "ok",
      "summary_signals": [
        "Item 5.02 — Director or officer departure, election or appointment — leadership and compensation change."
      ],
      "score_breakdown": {
        "formula": "min(100, round(top_item_base_score + 0.15 * sum(other non-routine item base scores >= 40)))",
        "top_item_code": "5.02",
        "top_item_score": 62.0,
        "secondary_item_codes": [],
        "secondary_points": 0.0,
        "raw_total": 62.0,
        "final_score": 62,
        "score_capped": false
      }
    },
    {
      "cik": "0000320193",
      "company_name": "Apple Inc.",
      "ticker": "AAPL",
      "tickers": [
        "AAPL"
      ],
      "sic": "3571",
      "sic_description": "Electronic Computers",
      "location": null,
      "accession_number": "0001140361-26-000199",
      "form": "8-K",
      "is_amendment": false,
      "filing_date": "2026-01-02",
      "report_date": "2025-12-30",
      "acceptance_datetime": "2026-01-02T21:30:52.000Z",
      "items_raw": "5.02",
      "item_codes": [
        "5.02"
      ],
      "primary_document": "ef20060722_8k.htm",
      "filing_url": "https://www.sec.gov/Archives/edgar/data/320193/000114036126000199/0001140361-26-000199-index.htm",
      "document_url": "https://www.sec.gov/Archives/edgar/data/320193/000114036126000199/ef20060722_8k.htm",
      "event_severity_score": 62,
      "alert_level": "high",
      "primary_category": "leadership_change",
      "categories": [
        "leadership_change"
      ],
      "item_details": [
        {
          "code": "5.02",
          "label": "Departure/Election/Appointment of Directors or Certain Officers",
          "category": "leadership_change",
          "base_score": 62,
          "routine": false
        }
      ],
      "is_routine": false,
      "data_quality": "ok",
      "summary_signals": [
        "Item 5.02 — Director or officer departure, election or appointment — leadership and compensation change."
      ],
      "score_breakdown": {
        "formula": "min(100, round(top_item_base_score + 0.15 * sum(other non-routine item base scores >= 40)))",
        "top_item_code": "5.02",
        "top_item_score": 62.0,
        "secondary_item_codes": [],
        "secondary_points": 0.0,
        "raw_total": 62.0,
        "final_score": 62,
        "score_capped": false
      }
    },
    {
      "cik": "0000320193",
      "company_name": "Apple Inc.",
      "ticker": "AAPL",
      "tickers": [
        "AAPL"
      ],
      "sic": "3571",
      "sic_description": "Electronic Computers",
      "location": null,
      "accession_number": "0001140361-25-044561",
      "form": "8-K",
      "is_amendment": false,
      "filing_date": "2025-12-05",
      "report_date": "2025-12-04",
      "acceptance_datetime": "2025-12-05T21:31:42.000Z",
      "items_raw": "5.02",
      "item_codes": [
        "5.02"
      ],
      "primary_document": "ef20060722_8k.htm",
      "filing_url": "https://www.sec.gov/Archives/edgar/data/320193/000114036125044561/0001140361-25-044561-index.htm",
      "document_url": "https://www.sec.gov/Archives/edgar/data/320193/000114036125044561/ef20060722_8k.htm",
      "event_severity_score": 62,
      "alert_level": "high",
      "primary_category": "leadership_change",
      "categories": [
        "leadership_change"
      ],
      "item_details": [
        {
          "code": "5.02",
          "label": "Departure/Election/Appointment of Directors or Certain Officers",
          "category": "leadership_change",
          "base_score": 62,
          "routine": false
        }
      ],
      "is_routine": false,
      "data_quality": "ok",
      "summary_signals": [
        "Item 5.02 — Director or officer departure, election or appointment — leadership and compensation change."
      ],
      "score_breakdown": {
        "formula": "min(100, round(top_item_base_score + 0.15 * sum(other non-routine item base scores >= 40)))",
        "top_item_code": "5.02",
        "top_item_score": 62.0,
        "secondary_item_codes": [],
        "secondary_points": 0.0,
        "raw_total": 62.0,
        "final_score": 62,
        "score_capped": false
      }
    },
    {
      "cik": "0000320193",
      "company_name": "Apple Inc.",
      "ticker": "AAPL",
      "tickers": [
        "AAPL"
      ],
      "sic": "3571",
      "sic_description": "Electronic Computers",
      "location": null,
      "accession_number": "0001140361-25-027340",
      "form": "8-K",
      "is_amendment": false,
      "filing_date": "2025-07-25",
      "report_date": "2025-07-21",
      "acceptance_datetime": "2025-07-25T20:30:49.000Z",
      "items_raw": "5.02",
      "item_codes": [
        "5.02"
      ],
      "primary_document": "ef20052355_8k.htm",
      "filing_url": "https://www.sec.gov/Archives/edgar/data/320193/000114036125027340/0001140361-25-027340-index.htm",
      "document_url": "https://www.sec.gov/Archives/edgar/data/320193/000114036125027340/ef20052355_8k.htm",
      "event_severity_score": 62,
      "alert_level": "high",
      "primary_category": "leadership_change",
      "categories": [
        "leadership_change"
      ],
      "item_details": [
        {
          "code": "5.02",
          "label": "Departure/Election/Appointment of Directors or Certain Officers",
          "category": "leadership_change",
          "base_score": 62,
          "routine": false
        }
      ],
      "is_routine": false,
      "data_quality": "ok",
      "summary_signals": [
        "Item 5.02 — Director or officer departure, election or appointment — leadership and compensation change."
      ],
      "score_breakdown": {
        "formula": "min(100, round(top_item_base_score + 0.15 * sum(other non-routine item base scores >= 40)))",
        "top_item_code": "5.02",
        "top_item_score": 62.0,
        "secondary_item_codes": [],
        "secondary_points": 0.0,
        "raw_total": 62.0,
        "final_score": 62,
        "score_capped": false
      }
    }
  ],
  "events_truncated": true,
  "evidence": {
    "sources_checked": [
      "sec_edgar_submissions"
    ],
    "sources_failed": [],
    "source_errors": {},
    "partial": false,
    "resolved_by": "ticker",
    "tickers_requests": 0,
    "submissions_requests": 0,
    "efts_requests": 0,
    "filings_scope": "filings.recent",
    "filings_in_scope": 1001,
    "8k_filings_in_scope": 104,
    "oldest_filing_date_in_scope": "2015-10-27",
    "8k_filings_in_window": 19,
    "window_covers_scope": true
  },
  "disclaimer": "Informational event-signal scoring derived from SEC EDGAR Form 8-K metadata (item codes) only — not investment, legal or accounting advice, and not a review of the filing text. Verify against the linked SEC filing before acting. Independent tool, not affiliated with or endorsed by the U.S. Securities and Exchange Commission."
}
```

## 8. Error responses

`POST /v1/company-events` with `{}` → HTTP 422:

```json
{
  "detail": [
    {
      "type": "value_error",
      "loc": [
        "body"
      ],
      "msg": "Value error, Either `ticker` or `cik` is required.",
      "input": {},
      "ctx": {
        "error": {}
      }
    }
  ]
}
```

`POST /v1/company-events` with an unknown ticker → HTTP 422:

```json
{
  "detail": "Unknown ticker `ZZZZZ` in SEC company_tickers.json. Use the SEC ticker spelling (e.g. `BRK-B`) or pass `cik` instead."
}
```

`POST /v1/company-events` with an invalid Form 8-K item code → HTTP 422:

```json
{
  "detail": "Invalid Form 8-K item code(s): not-a-code. Expected format like `1.05` or `5.02` (normalized as X.XX)."
}
```

`POST /v1/cyber-incidents` with `days: 0` → HTTP 422:

```json
{
  "detail": [
    {
      "type": "greater_than_equal",
      "loc": [
        "body",
        "days"
      ],
      "msg": "Input should be greater than or equal to 1",
      "input": 0,
      "ctx": {
        "ge": 1
      }
    }
  ]
}
```

`POST /v1/executive-changes` with an invalid CIK → HTTP 422:

```json
{
  "detail": [
    {
      "type": "value_error",
      "loc": [
        "body",
        "cik"
      ],
      "msg": "Value error, `cik` must be 1–10 digits (optionally prefixed with CIK), e.g. `320193`.",
      "input": "not-a-cik",
      "ctx": {
        "error": {}
      }
    }
  ]
}
```

Validation failures return HTTP **422** (`detail` string or Pydantic error list); when `RAPIDAPI_PROXY_SECRET` is configured, a missing/invalid `X-RapidAPI-Proxy-Secret` returns **401**; when SEC EDGAR is unreachable, rate-limits/refuses the request (403/429) or returns an unusable response, the API returns **503**.

## 9. Reproduce

```bash
cd monetization_2500/rapidapi-06-sec-8k-signals
python3 -m pytest -q                  # 54 tests (46 mocked + 8 live)
python3 -m pytest -q -m 'not live'    # mocked only (offline)
uvicorn app.main:app --reload --port 8000
curl -s http://127.0.0.1:8000/health
curl -s -X POST http://127.0.0.1:8000/v1/company-events \
  -H 'Content-Type: application/json' \
  -d '{"ticker": "AAPL", "days": 730, "limit": 5}'
```
