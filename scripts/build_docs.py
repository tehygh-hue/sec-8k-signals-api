"""Regenerate docs/openapi.json and docs/SAMPLE_OUTPUT.md from the live app.

Usage (from the project root):
    python3 scripts/build_docs.py

Runs the full pytest suite (mocked + live smoke), captures the summary line,
then records real request/response pairs for every endpoint (live SEC EDGAR
calls: submissions JSON, company tickers, EDGAR full-text search) into
docs/SAMPLE_OUTPUT.md.
"""

from __future__ import annotations

import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402
from app.sources import clear_cache  # noqa: E402

DOCS = ROOT / "docs"


def _j(obj) -> str:
    return json.dumps(obj, ensure_ascii=False, indent=2)


def _for_doc(payload: dict) -> dict:
    """Drop the repeated ~120-line scoring_model table from displayed responses."""
    return {k: v for k, v in payload.items() if k != "scoring_model"}


def _run_pytest() -> str:
    proc = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "--no-header"],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    out = (proc.stdout or "") + (proc.stderr or "")
    lines = [ln for ln in out.strip().splitlines() if ln.strip()]
    summary = lines[-1] if lines else "(no pytest output)"
    if proc.returncode != 0:
        print(out)
        raise SystemExit(f"pytest failed with exit code {proc.returncode}")
    return summary


def _post(client: TestClient, path: str, body: dict) -> dict:
    r = client.post(path, json=body)
    if r.status_code != 200:
        raise SystemExit(f"live call failed: POST {path} -> {r.status_code} {r.text[:300]}")
    return r.json()


def _events_table(events: list[dict]) -> list[str]:
    rows = ["| Filing date | Form | Company / Ticker | Items | Category | Score | Alert |", "| --- | --- | --- | --- | --- | --- | --- |"]
    for e in events:
        who = e.get("company_name") or ""
        if e.get("ticker"):
            who = f"{who} ({e['ticker']})".strip()
        rows.append(
            f"| {e['filing_date']} | {e['form']} | {who or '—'} | {', '.join(e['item_codes']) or '—'} | "
            f"{e['primary_category']} | {e['event_severity_score']} | {e['alert_level']} |"
        )
    return rows


def main() -> None:
    DOCS.mkdir(parents=True, exist_ok=True)
    clear_cache()
    client = TestClient(app)

    # ---- static OpenAPI (for RapidAPI / API.market / Zyla import)
    spec = client.get("/openapi.json").json()
    (DOCS / "openapi.json").write_text(json.dumps(spec, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # ---- full pytest (mocked + live)
    pytest_summary = _run_pytest()

    # ---- live request/response pairs
    clear_cache()
    health = client.get("/health").json()

    aapl_events = _post(
        client,
        "/v1/company-events",
        {"ticker": "AAPL", "days": 730, "limit": 5},
    )
    unfi_cyber_company = _post(
        client,
        "/v1/company-events",
        {"cik": "1020859", "days": 1825, "item_codes": ["1.05"]},
    )
    cyber_market = _post(
        client,
        "/v1/cyber-incidents",
        {"days": 90, "limit": 10},
    )
    cyber_unfi = _post(
        client,
        "/v1/cyber-incidents",
        {"ticker": "UNFI", "days": 730},
    )
    exec_market = _post(
        client,
        "/v1/executive-changes",
        {"days": 7, "limit": 5},
    )
    exec_aapl = _post(
        client,
        "/v1/executive-changes",
        {"ticker": "AAPL", "days": 730, "limit": 5},
    )

    err_company_empty = client.post("/v1/company-events", json={}).json()
    err_company_ticker = client.post("/v1/company-events", json={"ticker": "ZZZZZ"}).json()
    err_company_item = client.post(
        "/v1/company-events", json={"ticker": "AAPL", "days": 30, "item_codes": ["not-a-code"]}
    ).json()
    err_cyber_days = client.post("/v1/cyber-incidents", json={"days": 0}).json()
    err_exec_cik = client.post("/v1/executive-changes", json={"cik": "not-a-cik"}).json()

    md: list[str] = []
    md.append("# SAMPLE_OUTPUT — SEC EDGAR 8-K Material Event & Risk Signal API")
    md.append("")
    md.append(f"- Generated: {datetime.now(timezone.utc).isoformat(timespec='seconds')}")
    md.append(f"- API version: **{health['version']}** · service: `{health['service']}`")
    md.append(f"- pytest result (mock + live): `{pytest_summary}`")
    md.append("")
    md.append(
        "All responses below were produced live: FastAPI `TestClient` → real SEC EDGAR endpoints "
        "(`data.sec.gov/submissions/CIK##########.json`, `www.sec.gov/files/company_tickers.json`, "
        "`efts.sec.gov/LATEST/search-index`; no API keys, declarative User-Agent). SEC filing data changes "
        "as companies file new 8-Ks, so counts, dates and scores may differ when you re-run. "
        "Every response is wrapped in the common envelope (`api_version`, `service`, `endpoint`, `request_id`, "
        "`generated_at`). The identical `scoring_model` block (full item base-score table) is returned by every "
        "endpoint and omitted from the JSON below for brevity — see `GET /` for the same table."
    )
    md.append("")

    md.append("## 1. GET /health")
    md.append("")
    md.append("```json")
    md.append(_j(health))
    md.append("```")
    md.append("")

    md.append("## 2. POST /v1/company-events — Apple (AAPL), last 730 days, limit 5")
    md.append("")
    md.append("```bash")
    md.append('curl -X POST "$BASE_URL/v1/company-events" -H "Content-Type: application/json" \\')
    md.append('  -d \'{"ticker": "AAPL", "days": 730, "limit": 5}\'')
    md.append("```")
    md.append("")
    s = aapl_events["summary"]
    md.append(
        f"Result: `8k_filings_matched` **{s['8k_filings_matched']}** · `non_routine_event_count` "
        f"**{s['non_routine_event_count']}** · `max_event_severity_score` **{s['max_event_severity_score']}** · "
        f"`company_risk_score` **{s['company_risk_score']}** ({s['alert_level']}) · `events_returned` "
        f"**{s['events_returned']}** of **{s['8k_filings_matched']}** matched (pool also contains routine "
        f"earnings/exhibit filings)."
    )
    md.append("")
    md.append("Company profile: `" + json.dumps(aapl_events["company"], ensure_ascii=False) + "`")
    md.append("")
    md.append("Summary signals:")
    md.append("")
    for sig in s["summary_signals"]:
        md.append(f"- {sig}")
    md.append("")
    md.append("Response (full JSON for `limit=5`):")
    md.append("")
    md.append("```json")
    md.append(_j(_for_doc(aapl_events)))
    md.append("```")
    md.append("")
    md.append("All matched events in the window (from the same company scan, `limit=100`):")
    md.append("")
    md.extend(_events_table(
        _post(client, "/v1/company-events", {"ticker": "AAPL", "days": 730, "limit": 100})["events"]
    ))
    md.append("")

    md.append("## 3. POST /v1/company-events — United Natural Foods (CIK 1020859), Item 1.05 cyber incident only, 1825 days")
    md.append("")
    md.append("```bash")
    md.append('curl -X POST "$BASE_URL/v1/company-events" -H "Content-Type: application/json" \\')
    md.append('  -d \'{"cik": "1020859", "days": 1825, "item_codes": ["1.05"]}\'')
    md.append("```")
    md.append("")
    if unfi_cyber_company["events"]:
        ev = unfi_cyber_company["events"][0]
        md.append(
            f"Result: `event_severity_score` **{ev['event_severity_score']}** · `alert_level` **{ev['alert_level']}** · "
            f"`primary_category` **{ev['primary_category']}** · `items` **{','.join(ev['item_codes'])}** · "
            f"`filing_date` **{ev['filing_date']}** · `company_risk_score` "
            f"**{unfi_cyber_company['summary']['company_risk_score']}**"
        )
        md.append("")
    md.append("```json")
    md.append(_j(_for_doc(unfi_cyber_company)))
    md.append("```")
    md.append("")

    md.append("## 4. POST /v1/cyber-incidents — market-wide Item 1.05 scan, last 90 days, limit 10")
    md.append("")
    md.append("```bash")
    md.append('curl -X POST "$BASE_URL/v1/cyber-incidents" -H "Content-Type: application/json" \\')
    md.append('  -d \'{"days": 90, "limit": 10}\'')
    md.append("```")
    md.append("")
    s = cyber_market["summary"]
    md.append(
        f"Result: EDGAR full-text matches `{s['total_matches']}` · hits scanned `{s['hits_scanned']}` · "
        f"`events_matched` **{s['events_matched']}** from **{s['companies_affected']}** companies · "
        f"`max_event_severity_score` **{s['max_event_severity_score']}** ({s['alert_level']})"
    )
    md.append("")
    md.append("| Company | Ticker | Filing date | Items | Score | Alert | Filing |")
    md.append("| --- | --- | --- | --- | --- | --- | --- |")
    for e in cyber_market["events"]:
        md.append(
            f"| {e['company_name']} | {e.get('ticker') or '—'} | {e['filing_date']} | {', '.join(e['item_codes'])} | "
            f"{e['event_severity_score']} | {e['alert_level']} | [SEC filing]({e['filing_url']}) |"
        )
    md.append("")
    md.append("Response (full JSON):")
    md.append("")
    md.append("```json")
    md.append(_j(_for_doc(cyber_market)))
    md.append("```")
    md.append("")

    md.append("## 5. POST /v1/cyber-incidents — company-scoped (UNFI), last 730 days")
    md.append("")
    md.append("```bash")
    md.append('curl -X POST "$BASE_URL/v1/cyber-incidents" -H "Content-Type: application/json" \\')
    md.append('  -d \'{"ticker": "UNFI", "days": 730}\'')
    md.append("```")
    md.append("")
    md.append(f"Summary: `{_j(cyber_unfi['summary'])}`")
    md.append("")
    md.append("Response (full JSON):")
    md.append("")
    md.append("```json")
    md.append(_j(_for_doc(cyber_unfi)))
    md.append("```")
    md.append("")

    md.append("## 6. POST /v1/executive-changes — market-wide Item 5.02 scan, last 7 days, limit 5")
    md.append("")
    md.append("```bash")
    md.append('curl -X POST "$BASE_URL/v1/executive-changes" -H "Content-Type: application/json" \\')
    md.append('  -d \'{"days": 7, "limit": 5}\'')
    md.append("```")
    md.append("")
    s = exec_market["summary"]
    md.append(
        f"Result: EDGAR full-text matches `{s['total_matches']}` · hits scanned `{s['hits_scanned']}` "
        f"(`search_truncated` **{s['search_truncated']}**, pages **{s['pages_scanned']}**) · "
        f"`events_matched` **{s['events_matched']}** from **{s['companies_affected']}** companies · "
        f"`max_event_severity_score` **{s['max_event_severity_score']}** ({s['alert_level']})"
    )
    md.append("")
    md.extend(_events_table([
        {
            "filing_date": e["filing_date"],
            "form": e["form"],
            "company_name": e["company_name"],
            "ticker": e.get("ticker"),
            "item_codes": e["item_codes"],
            "primary_category": e["primary_category"],
            "event_severity_score": e["event_severity_score"],
            "alert_level": e["alert_level"],
        }
        for e in exec_market["events"]
    ]))
    md.append("")
    md.append("Response (full JSON for `limit=5`):")
    md.append("")
    md.append("```json")
    md.append(_j(_for_doc(exec_market)))
    md.append("```")
    md.append("")

    md.append("## 7. POST /v1/executive-changes — company-scoped (AAPL), last 730 days, limit 5")
    md.append("")
    md.append("```bash")
    md.append('curl -X POST "$BASE_URL/v1/executive-changes" -H "Content-Type: application/json" \\')
    md.append('  -d \'{"ticker": "AAPL", "days": 730, "limit": 5}\'')
    md.append("```")
    md.append("")
    md.append(f"Summary: `{_j(exec_aapl['summary'])}`")
    md.append("")
    md.append("```json")
    md.append(_j(_for_doc(exec_aapl)))
    md.append("```")
    md.append("")

    md.append("## 8. Error responses")
    md.append("")
    md.append("`POST /v1/company-events` with `{}` → HTTP 422:")
    md.append("")
    md.append("```json")
    md.append(_j(err_company_empty))
    md.append("```")
    md.append("")
    md.append("`POST /v1/company-events` with an unknown ticker → HTTP 422:")
    md.append("")
    md.append("```json")
    md.append(_j(err_company_ticker))
    md.append("```")
    md.append("")
    md.append("`POST /v1/company-events` with an invalid Form 8-K item code → HTTP 422:")
    md.append("")
    md.append("```json")
    md.append(_j(err_company_item))
    md.append("```")
    md.append("")
    md.append("`POST /v1/cyber-incidents` with `days: 0` → HTTP 422:")
    md.append("")
    md.append("```json")
    md.append(_j(err_cyber_days))
    md.append("```")
    md.append("")
    md.append("`POST /v1/executive-changes` with an invalid CIK → HTTP 422:")
    md.append("")
    md.append("```json")
    md.append(_j(err_exec_cik))
    md.append("```")
    md.append("")
    md.append(
        "Validation failures return HTTP **422** (`detail` string or Pydantic error list); when "
        "`RAPIDAPI_PROXY_SECRET` is configured, a missing/invalid `X-RapidAPI-Proxy-Secret` returns **401**; "
        "when SEC EDGAR is unreachable, rate-limits/refuses the request (403/429) or returns an unusable "
        "response, the API returns **503**."
    )
    md.append("")

    md.append("## 9. Reproduce")
    md.append("")
    md.append("```bash")
    md.append("cd monetization_2500/rapidapi-06-sec-8k-signals")
    md.append("python3 -m pytest -q                  # 54 tests (46 mocked + 8 live)")
    md.append("python3 -m pytest -q -m 'not live'    # mocked only (offline)")
    md.append("uvicorn app.main:app --reload --port 8000")
    md.append("curl -s http://127.0.0.1:8000/health")
    md.append("curl -s -X POST http://127.0.0.1:8000/v1/company-events \\")
    md.append("  -H 'Content-Type: application/json' \\")
    md.append('  -d \'{"ticker": "AAPL", "days": 730, "limit": 5}\'')
    md.append("```")
    md.append("")

    (DOCS / "SAMPLE_OUTPUT.md").write_text("\n".join(md), encoding="utf-8")
    print("wrote docs/openapi.json and docs/SAMPLE_OUTPUT.md")
    print("pytest:", pytest_summary)
    print(
        "live summary:",
        {
            "aapl_events_730d": aapl_events["summary"]["8k_filings_matched"],
            "aapl_company_risk_score": aapl_events["summary"]["company_risk_score"],
            "unfi_cyber_events": unfi_cyber_company["summary"]["8k_filings_matched"],
            "cyber_market_events_90d": cyber_market["summary"]["events_matched"],
            "cyber_market_companies": cyber_market["summary"]["companies_affected"],
            "exec_market_events_7d": exec_market["summary"]["events_matched"],
            "exec_market_total": exec_market["summary"]["total_matches"],
            "exec_market_searched": exec_market["summary"]["hits_scanned"],
            "exec_aapl_events_730d": exec_aapl["summary"]["events_matched"],
        },
    )


if __name__ == "__main__":
    main()
