"""SEC Form 8-K material-event scoring engine.

Deterministic, auditable scoring derived from the structured Form 8-K ``items``
field that SEC EDGAR publishes for every filing (e.g. ``"1.05,9.01"``):

    event_severity_score = min(100, round(
        top_item_base_score
        + 0.15 * sum(base_score of other non-routine items with base_score >= 40)
    ))

    alert_level:  critical 80-100 · high 60-79 · medium 40-59 · low 20-39 · info 0-19

    company_risk_score = min(100, round(
        top non-routine event score
        + min(10, 2 * count(other non-routine events with score >= 50))
    ))   (0 when the company has no non-routine 8-K in the window)

Item base scores follow the SEC's Form 8-K item numbering (1.01 material
agreement ... 9.01 exhibits). Routine items (2.02 earnings, 5.07 shareholder
vote, 6.01/6.05 ABS disclosures, 7.01 Reg FD, 8.01 other events, 9.01 exhibits)
are scored but never compound the score and never contribute to the company
risk score, so quarterly earnings alone do not flag a company as high risk.
"""

from __future__ import annotations

import math
import re
from datetime import date, datetime, timedelta, timezone
from typing import Any

from .sources import SourceClient, normalize_cik

SCORING_VERSION = "1.0"

EVENT_ACCUMULATION_FACTOR = 0.15   # weight of additional material items in one 8-K
COMPANY_REPEAT_BONUS = 2           # points per additional non-routine 8-K event (score >= 50)
COMPANY_REPEAT_BONUS_CAP = 10      # maximum total repeat bonus for the company score
COMPANY_REPEAT_MIN_SCORE = 50      # additional events below this never add the repeat bonus
MATERIAL_EVENT_MIN_SCORE = 40      # items/events below this never compound
MAX_SCORE = 100.0

ALERT_CRITICAL = "critical"
ALERT_HIGH = "high"
ALERT_MEDIUM = "medium"
ALERT_LOW = "low"
ALERT_INFO = "info"
ALERT_LEVELS = [ALERT_CRITICAL, ALERT_HIGH, ALERT_MEDIUM, ALERT_LOW, ALERT_INFO]

EFTS_MAX_PAGES = 5  # 500 hits max per market-wide scan (be polite to SEC EDGAR)

DISCLAIMER = (
    "Informational event-signal scoring derived from SEC EDGAR Form 8-K metadata (item codes) only — "
    "not investment, legal or accounting advice, and not a review of the filing text. "
    "Verify against the linked SEC filing before acting. Independent tool, not affiliated with or "
    "endorsed by the U.S. Securities and Exchange Commission."
)

# --------------------------------------------------------------------------- #
# Form 8-K item catalog (official item numbering)
# --------------------------------------------------------------------------- #
ITEM_CATALOG: dict[str, dict[str, Any]] = {
    "1.01": {
        "label": "Entry into a Material Definitive Agreement",
        "category": "material_agreement",
        "base_score": 65,
        "routine": False,
        "signal": "Material definitive agreement signed — review counterparty, deal size and termination terms.",
    },
    "1.02": {
        "label": "Termination of a Material Definitive Agreement",
        "category": "agreement_termination",
        "base_score": 72,
        "routine": False,
        "signal": "Material definitive agreement terminated — assess lost revenue, contract exposure and guidance impact.",
    },
    "1.03": {
        "label": "Bankruptcy or Receivership",
        "category": "bankruptcy",
        "base_score": 100,
        "routine": False,
        "signal": "Bankruptcy or receivership — severe impairment risk for equity and creditor claims.",
    },
    "1.04": {
        "label": "Mine Safety — Reporting of Shutdowns and Patterns of Violations",
        "category": "mine_safety",
        "base_score": 58,
        "routine": False,
        "signal": "Mine safety shutdown or violation pattern disclosed — check operations and regulatory exposure.",
    },
    "1.05": {
        "label": "Material Cybersecurity Incidents",
        "category": "cyber_incident",
        "base_score": 92,
        "routine": False,
        "signal": "Material cybersecurity incident disclosed — assess breach scope, data exposure and incident-response status.",
    },
    "2.01": {
        "label": "Completion of Acquisition or Disposition of Assets",
        "category": "acquisition_disposition",
        "base_score": 70,
        "routine": False,
        "signal": "Material acquisition or disposition completed — model financial-statement and segment impact.",
    },
    "2.02": {
        "label": "Results of Operations and Financial Condition",
        "category": "earnings",
        "base_score": 50,
        "routine": True,
        "signal": "Quarterly or annual results (earnings) released — check revenue, EPS and guidance.",
    },
    "2.03": {
        "label": "Creation of a Direct Financial Obligation or an Off-Balance Sheet Arrangement",
        "category": "financing",
        "base_score": 55,
        "routine": False,
        "signal": "New direct financial obligation or off-balance-sheet arrangement — check leverage and covenants.",
    },
    "2.04": {
        "label": "Triggering Events That Accelerate or Increase a Direct Financial Obligation",
        "category": "debt_acceleration",
        "base_score": 78,
        "routine": False,
        "signal": "Debt acceleration or covenant trigger — liquidity and default risk.",
    },
    "2.05": {
        "label": "Costs Associated with Exit or Disposal Activities",
        "category": "exit_costs",
        "base_score": 68,
        "routine": False,
        "signal": "Exit or disposal costs — restructuring charges disclosed.",
    },
    "2.06": {
        "label": "Material Impairments",
        "category": "impairment",
        "base_score": 85,
        "routine": False,
        "signal": "Material impairment — asset write-down disclosed.",
    },
    "3.01": {
        "label": "Notice of Delisting or Failure to Satisfy a Continued Listing Rule",
        "category": "delisting",
        "base_score": 80,
        "routine": False,
        "signal": "Delisting notice or listing-standard failure — liquidity and compliance risk.",
    },
    "3.02": {
        "label": "Unregistered Sales of Equity Securities",
        "category": "equity_sale",
        "base_score": 35,
        "routine": False,
        "signal": "Unregistered equity sale — dilution and financing-terms signal.",
    },
    "3.03": {
        "label": "Material Modification to Rights of Security Holders",
        "category": "shareholder_rights",
        "base_score": 58,
        "routine": False,
        "signal": "Material change to security-holder rights — check dividend, preferred and conversion terms.",
    },
    "4.01": {
        "label": "Changes in Registrant's Certifying Accountant",
        "category": "auditor_change",
        "base_score": 74,
        "routine": False,
        "signal": "Change in certifying accountant — auditor change is a potential accounting-risk flag.",
    },
    "4.02": {
        "label": "Non-Reliance on Previously Issued Financial Statements",
        "category": "restatement",
        "base_score": 90,
        "routine": False,
        "signal": "Non-reliance on previously issued financial statements — restatement risk.",
    },
    "5.01": {
        "label": "Changes in Control of Registrant",
        "category": "change_of_control",
        "base_score": 82,
        "routine": False,
        "signal": "Change in control of the registrant — ownership and governance shift.",
    },
    "5.02": {
        "label": "Departure/Election/Appointment of Directors or Certain Officers",
        "category": "leadership_change",
        "base_score": 62,
        "routine": False,
        "signal": "Director or officer departure, election or appointment — leadership and compensation change.",
    },
    "5.03": {
        "label": "Amendments to Articles of Incorporation or Bylaws; Change in Fiscal Year",
        "category": "bylaws_change",
        "base_score": 45,
        "routine": False,
        "signal": "Amendment to articles/bylaws or fiscal-year change — governance change.",
    },
    "5.04": {
        "label": "Temporary Suspension of Trading Under Employee Benefit Plans",
        "category": "benefit_plan_suspension",
        "base_score": 50,
        "routine": False,
        "signal": "Temporary trading suspension under employee benefit plans — blackout event.",
    },
    "5.05": {
        "label": "Amendments to the Registrant's Code of Ethics, or Waiver of a Provision",
        "category": "ethics_change",
        "base_score": 30,
        "routine": False,
        "signal": "Code of ethics amendment or waiver — governance signal.",
    },
    "5.06": {
        "label": "Change in Shell Company Status",
        "category": "shell_status",
        "base_score": 40,
        "routine": False,
        "signal": "Change in shell-company status — company status transition.",
    },
    "5.07": {
        "label": "Submission of Matters to a Vote of Security Holders",
        "category": "shareholder_vote",
        "base_score": 20,
        "routine": True,
        "signal": "Shareholder vote results — routine annual or special meeting outcome.",
    },
    "6.01": {
        "label": "ABS Informational and Computational Material",
        "category": "abs_event",
        "base_score": 15,
        "routine": True,
        "signal": "ABS informational and computational material — routine structured-finance disclosure.",
    },
    "6.02": {
        "label": "Change of Servicer or Trustee",
        "category": "abs_event",
        "base_score": 35,
        "routine": False,
        "signal": "Change of servicer or trustee — ABS servicing change.",
    },
    "6.03": {
        "label": "Change in Credit Enhancement or Other External Support",
        "category": "abs_event",
        "base_score": 35,
        "routine": False,
        "signal": "Change in ABS credit enhancement or external support.",
    },
    "6.04": {
        "label": "Failure to Make a Required Distribution",
        "category": "abs_event",
        "base_score": 62,
        "routine": False,
        "signal": "Failure to make a required distribution — ABS payment failure.",
    },
    "6.05": {
        "label": "Securities Act Updating Disclosure",
        "category": "abs_event",
        "base_score": 15,
        "routine": True,
        "signal": "Securities Act updating disclosure — routine ABS filing.",
    },
    "7.01": {
        "label": "Regulation FD Disclosure",
        "category": "regulation_fd",
        "base_score": 25,
        "routine": True,
        "signal": "Regulation FD disclosure — voluntary public disclosure.",
    },
    "8.01": {
        "label": "Other Events",
        "category": "other_events",
        "base_score": 25,
        "routine": True,
        "signal": "Other events — voluntary event disclosure.",
    },
    "9.01": {
        "label": "Financial Statements and Exhibits",
        "category": "exhibits",
        "base_score": 5,
        "routine": True,
        "signal": "Financial statements and exhibits filed — routine companion item.",
    },
}

ROUTINE_ITEM_CODES = {code for code, info in ITEM_CATALOG.items() if info["routine"]}

_ITEM_TOKEN_RE = re.compile(r"^(?:item\s*)?(\d)\.(\d{1,2})$", re.IGNORECASE)
_SPLIT_RE = re.compile(r"[,;\n]+")
_WS_RE = re.compile(r"\s+")


class InputError(ValueError):
    """Invalid request input (mapped to HTTP 422)."""


# --------------------------------------------------------------------------- #
# Small helpers
# --------------------------------------------------------------------------- #
def round_half_up(value: float, digits: int = 0) -> float:
    factor = 10 ** digits
    return math.floor(value * factor + 0.5) / factor


def truncate_text(value: Any, limit: int) -> str:
    text = _WS_RE.sub(" ", str(value or "")).strip()
    if len(text) <= limit:
        return text
    return text[: limit - 1].rstrip() + "…"


def _parse_iso_date(value: Any) -> date | None:
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    text = str(value).strip()
    if not text:
        return None
    try:
        return date.fromisoformat(text[:10])
    except ValueError:
        return None


def parse_as_of(as_of: Any = None) -> date:
    if as_of is None or (isinstance(as_of, str) and not as_of.strip()):
        return datetime.now(timezone.utc).date()
    parsed = _parse_iso_date(as_of)
    if parsed is None:
        raise InputError("`as_of` must be an ISO date (YYYY-MM-DD).")
    return parsed


# --------------------------------------------------------------------------- #
# Item code parsing / scoring
# --------------------------------------------------------------------------- #
def _normalize_code_token(token: Any) -> str | None:
    match = _ITEM_TOKEN_RE.match(str(token or "").strip())
    if not match:
        return None
    return f"{match.group(1)}.{int(match.group(2)):02d}"


def normalize_item_codes(raw: Any) -> list[str]:
    """Parse EDGAR's item field (``"1.05,9.01"``, list, None) into clean codes.

    Tokens that are not Form 8-K item codes are ignored. Order is preserved and
    duplicates removed.
    """
    if raw is None:
        return []
    if isinstance(raw, str):
        tokens = [t for t in _SPLIT_RE.split(raw) if t.strip()]
    elif isinstance(raw, (list, tuple)):
        tokens = [str(t) for t in raw]
    else:
        tokens = [str(raw)]
    codes: list[str] = []
    for token in tokens:
        code = _normalize_code_token(token)
        if code and code not in codes:
            codes.append(code)
    return codes


def normalize_item_filter(raw: Any) -> list[str] | None:
    """Validate a requested item-code filter (list or comma-separated string)."""
    if raw is None:
        return None
    if isinstance(raw, str):
        tokens = [t.strip() for t in _SPLIT_RE.split(raw) if t.strip()]
    elif isinstance(raw, (list, tuple)):
        tokens = [str(t).strip() for t in raw if str(t).strip()]
    else:
        raise InputError("`item_codes` must be a list of Form 8-K item codes or a comma-separated string.")
    if not tokens:
        return None
    out: list[str] = []
    invalid: list[str] = []
    for token in tokens:
        code = _normalize_code_token(token)
        if code is None:
            invalid.append(str(token))
        elif code not in out:
            out.append(code)
    if invalid:
        raise InputError(
            "Invalid Form 8-K item code(s): "
            + ", ".join(invalid[:5])
            + ". Expected format like `1.05` or `5.02` (normalized as X.XX)."
        )
    return out


def item_info(code: str) -> dict[str, Any]:
    entry = ITEM_CATALOG.get(code)
    if entry:
        return {
            "code": code,
            "label": entry["label"],
            "category": entry["category"],
            "base_score": float(entry["base_score"]),
            "routine": bool(entry["routine"]),
            "signal": entry["signal"],
        }
    return {
        "code": code,
        "label": f"Unclassified Form 8-K item {code}",
        "category": "other",
        "base_score": 35.0,
        "routine": False,
        "signal": f"Unclassified Form 8-K item {code} — review the filing.",
    }


def alert_level_for_score(score: float | None) -> str:
    value = float(score or 0)
    if value >= 80:
        return ALERT_CRITICAL
    if value >= 60:
        return ALERT_HIGH
    if value >= 40:
        return ALERT_MEDIUM
    if value >= 20:
        return ALERT_LOW
    return ALERT_INFO


def compute_event_score(item_codes: list[str]) -> dict[str, Any]:
    """Score one Form 8-K filing from its item codes."""
    codes = list(dict.fromkeys(item_codes or []))
    if not codes:
        return {
            "event_severity_score": 0,
            "alert_level": ALERT_INFO,
            "primary_category": "unspecified",
            "categories": [],
            "item_details": [],
            "is_routine": False,
            "data_quality": "items_missing",
            "summary_signals": [],
            "score_breakdown": {
                "formula": (
                    "min(100, round(top_item_base_score + 0.15 * sum(other non-routine "
                    "item base scores >= 40)))"
                ),
                "top_item_code": None,
                "top_item_score": 0.0,
                "secondary_item_codes": [],
                "secondary_points": 0.0,
                "raw_total": 0.0,
                "final_score": 0,
                "score_capped": False,
            },
        }

    infos = [item_info(code) for code in codes]
    # Highest base score wins; ties go to the earlier-listed item.
    top_idx = max(range(len(infos)), key=lambda i: (infos[i]["base_score"], -i))
    top = infos[top_idx]

    secondary = [
        info
        for i, info in enumerate(infos)
        if i != top_idx
        and info["code"] not in ROUTINE_ITEM_CODES
        and info["base_score"] >= MATERIAL_EVENT_MIN_SCORE
    ]
    secondary_sum = sum(info["base_score"] for info in secondary)
    raw_total = top["base_score"] + EVENT_ACCUMULATION_FACTOR * secondary_sum
    final_score = int(round_half_up(min(MAX_SCORE, raw_total)))

    ordered_infos = sorted(infos, key=lambda x: (-x["base_score"], codes.index(x["code"])))
    categories: list[str] = []
    for info in ordered_infos:
        if info["category"] not in categories:
            categories.append(info["category"])

    summary_signals = [
        f"Item {info['code']} — {info['signal']}" for info in ordered_infos
    ][:8]

    return {
        "event_severity_score": final_score,
        "alert_level": alert_level_for_score(final_score),
        "primary_category": top["category"],
        "categories": categories,
        "item_details": [
            {
                "code": info["code"],
                "label": info["label"],
                "category": info["category"],
                "base_score": int(info["base_score"]),
                "routine": info["routine"],
            }
            for info in ordered_infos
        ],
        "is_routine": all(code in ROUTINE_ITEM_CODES for code in codes),
        "data_quality": "ok",
        "summary_signals": summary_signals,
        "score_breakdown": {
            "formula": (
                "min(100, round(top_item_base_score + 0.15 * sum(other non-routine "
                "item base scores >= 40)))"
            ),
            "top_item_code": top["code"],
            "top_item_score": top["base_score"],
            "secondary_item_codes": [info["code"] for info in secondary],
            "secondary_points": round_half_up(EVENT_ACCUMULATION_FACTOR * secondary_sum, 2),
            "raw_total": round_half_up(raw_total, 2),
            "final_score": final_score,
            "score_capped": raw_total > MAX_SCORE,
        },
    }


def scoring_model() -> dict[str, Any]:
    return {
        "scoring_version": SCORING_VERSION,
        "event_formula": (
            "event_severity_score = min(100, round(top_item_base_score + "
            "0.15 * sum(other non-routine item base scores >= 40)))"
        ),
        "company_formula": (
            "company_risk_score = min(100, round(top non-routine event score + "
            "min(10, 2 * count(other non-routine events with score >= 50)))); 0 if no non-routine 8-K"
        ),
        "accumulation_factor_event": EVENT_ACCUMULATION_FACTOR,
        "company_repeat_bonus_per_event": COMPANY_REPEAT_BONUS,
        "company_repeat_bonus_cap": COMPANY_REPEAT_BONUS_CAP,
        "company_repeat_min_score": COMPANY_REPEAT_MIN_SCORE,
        "material_event_min_score": MATERIAL_EVENT_MIN_SCORE,
        "max_score": MAX_SCORE,
        "alert_levels": {
            "critical": "80-100",
            "high": "60-79",
            "medium": "40-59",
            "low": "20-39",
            "info": "0-19",
        },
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
    }


# --------------------------------------------------------------------------- #
# Company resolution
# --------------------------------------------------------------------------- #
def resolve_identifier(
    sc: SourceClient, *, ticker: str | None = None, cik: str | None = None
) -> dict[str, Any]:
    ticker_txt = str(ticker).strip().upper() if ticker is not None and str(ticker).strip() else None
    cik_txt = str(cik).strip() if cik is not None and str(cik).strip() else None
    if not ticker_txt and not cik_txt:
        raise InputError("Either `ticker` or `cik` is required.")

    if cik_txt:
        cik10 = normalize_cik(cik_txt)
        resolved = {"cik": cik10, "ticker": ticker_txt, "name": None, "resolved_by": "cik"}
        if ticker_txt:
            entry = sc.resolve_ticker(ticker_txt)
            if entry["cik"] != cik10:
                raise InputError(
                    f"`ticker` {ticker_txt} resolves to CIK {entry['cik']}, "
                    f"which does not match the supplied `cik` {cik10}."
                )
            resolved["ticker"] = entry["ticker"]
            resolved["name"] = entry["name"]
        return resolved

    return sc.resolve_ticker(ticker_txt or "")


def _company_from_submissions(subs: dict[str, Any], resolved: dict[str, Any]) -> dict[str, Any]:
    cik10 = str(subs.get("cik") or resolved["cik"]).zfill(10)
    tickers = [str(t).upper() for t in (subs.get("tickers") or []) if str(t).strip()]
    ticker = tickers[0] if tickers else resolved.get("ticker")
    return {
        "cik": cik10,
        "cik_int": int(cik10),
        "name": subs.get("name"),
        "ticker": ticker,
        "tickers": tickers,
        "exchanges": subs.get("exchanges") or [],
        "sic": subs.get("sic"),
        "sic_description": subs.get("sicDescription"),
        "fiscal_year_end": subs.get("fiscalYearEnd"),
        "category": subs.get("category"),
        "state_of_incorporation": subs.get("stateOfIncorporationDescription"),
        "website": subs.get("website"),
    }


# --------------------------------------------------------------------------- #
# Event building
# --------------------------------------------------------------------------- #
def _edgar_urls(cik10: Any, accession: str, primary_document: str | None) -> tuple[str | None, str | None]:
    cik_text = str(cik10 or "")
    acc = str(accession or "")
    if not cik_text.isdigit() or not acc:
        return None, None
    nd = acc.replace("-", "")
    base = f"https://www.sec.gov/Archives/edgar/data/{int(cik_text)}/{nd}"
    filing_url = f"{base}/{acc}-index.htm"
    document_url = f"{base}/{primary_document}" if primary_document else None
    return filing_url, document_url


def _event_from_row(row: dict[str, Any], cik10: Any) -> dict[str, Any]:
    """Build a scored event from a submissions row or a normalized FTS hit."""
    raw_items = row.get("items")
    item_codes = normalize_item_codes(raw_items)
    score = compute_event_score(item_codes)
    form = str(row.get("form") or "8-K")
    accession = str(row.get("accessionNumber") or "")
    primary_doc = row.get("primaryDocument") or None
    filing_url, document_url = _edgar_urls(cik10, accession, primary_doc)

    return {
        "accession_number": accession,
        "form": form,
        "is_amendment": form.upper().endswith("/A"),
        "filing_date": row.get("filingDate"),
        "report_date": row.get("reportDate") or None,
        "acceptance_datetime": row.get("acceptanceDateTime") or None,
        "items_raw": raw_items if isinstance(raw_items, str) else ",".join(item_codes),
        "item_codes": item_codes,
        "primary_document": primary_doc,
        "filing_url": filing_url,
        "document_url": document_url,
        **score,
    }


def _subscription_rows(subs: dict[str, Any]) -> list[dict[str, Any]]:
    """Turn ``filings.recent`` columnar arrays into a list of filing dicts."""
    recent = (subs.get("filings") or {}).get("recent") or {}
    forms = recent.get("form") or []
    rows: list[dict[str, Any]] = []
    for i in range(len(forms)):
        def _get(name: str, idx: int = i) -> Any:
            values = recent.get(name) or []
            return values[idx] if idx < len(values) else None

        rows.append(
            {
                "accessionNumber": _get("accessionNumber"),
                "filingDate": _get("filingDate"),
                "reportDate": _get("reportDate"),
                "acceptanceDateTime": _get("acceptanceDateTime"),
                "form": _get("form"),
                "items": _get("items") or "",
                "primaryDocument": _get("primaryDocument"),
            }
        )
    return rows


def _flat_event(event: dict[str, Any], company_slim: dict[str, Any]) -> dict[str, Any]:
    return {**company_slim, **event}


def _company_slim_from_payload(company: dict[str, Any], location: str | None = None) -> dict[str, Any]:
    return {
        "cik": company.get("cik"),
        "company_name": company.get("name"),
        "ticker": company.get("ticker"),
        "tickers": company.get("tickers") or [],
        "sic": company.get("sic"),
        "sic_description": company.get("sic_description"),
        "location": location,
    }


def _company_slim_from_hit(hit: dict[str, Any]) -> dict[str, Any]:
    return {
        "cik": hit.get("cik"),
        "company_name": hit.get("company_name"),
        "ticker": hit.get("ticker"),
        "tickers": hit.get("tickers") or [],
        "sic": hit.get("sic"),
        "sic_description": None,
        "location": hit.get("location"),
    }


# --------------------------------------------------------------------------- #
# Company-level aggregation
# --------------------------------------------------------------------------- #
def _compact_event_ref(ev: dict[str, Any], *, include_company: bool = False) -> dict[str, Any]:
    ref: dict[str, Any] = {
        "accession_number": ev["accession_number"],
        "filing_date": ev["filing_date"],
        "form": ev["form"],
        "item_codes": ev["item_codes"],
        "primary_category": ev["primary_category"],
        "event_severity_score": ev["event_severity_score"],
        "alert_level": ev["alert_level"],
        "filing_url": ev["filing_url"],
    }
    if include_company:
        ref["cik"] = ev.get("cik")
        ref["company_name"] = ev.get("company_name")
        ref["ticker"] = ev.get("ticker")
    return ref


def _company_summary(events: list[dict[str, Any]], days: int, as_of: date) -> dict[str, Any]:
    scores = [e["event_severity_score"] for e in events]
    max_score = max(scores) if scores else 0
    non_routine = [e for e in events if not e["is_routine"] and e.get("data_quality") == "ok"]
    material = [e for e in non_routine if e["event_severity_score"] >= MATERIAL_EVENT_MIN_SCORE]

    if non_routine:
        ranked = sorted(
            non_routine,
            key=lambda e: (e["event_severity_score"], e["filing_date"] or ""),
            reverse=True,
        )
        top_score = ranked[0]["event_severity_score"]
        additional = sum(
            1 for e in ranked[1:] if e["event_severity_score"] >= COMPANY_REPEAT_MIN_SCORE
        )
        repeat_bonus = min(COMPANY_REPEAT_BONUS_CAP, COMPANY_REPEAT_BONUS * additional)
        raw_company = top_score + repeat_bonus
        company_score = int(round_half_up(min(MAX_SCORE, raw_company)))
    else:
        top_score = 0
        additional = 0
        repeat_bonus = 0
        raw_company = 0.0
        company_score = 0

    category_counts: dict[str, int] = {}
    item_counts: dict[str, int] = {}
    for ev in events:
        category_counts[ev["primary_category"]] = category_counts.get(ev["primary_category"], 0) + 1
        for code in ev["item_codes"]:
            item_counts[code] = item_counts.get(code, 0) + 1

    latest_material = None
    if non_routine:
        by_date = sorted(non_routine, key=lambda e: (e["filing_date"] or "", e["acceptance_datetime"] or ""), reverse=True)
        latest_material = next((e for e in by_date if e["event_severity_score"] >= 50), None)

    signals: list[str] = []
    if not events:
        signals.append(f"No Form 8-K filings matched the filters in the {days}-day window ending {as_of.isoformat()}.")
    else:
        signals.append(
            f"{len(events)} Form 8-K filing(s) matched in the {days}-day window ending {as_of.isoformat()} "
            f"({len(non_routine)} non-routine, {len(material)} material ≥{MATERIAL_EVENT_MIN_SCORE}); "
            f"highest event severity {max_score} ({alert_level_for_score(max_score)})."
        )
        if non_routine:
            signals.append(
                f"Company risk score {company_score} ({alert_level_for_score(company_score)}) from "
                f"{len(non_routine)} non-routine 8-K event(s); routine earnings/exhibit filings excluded."
            )
        for ev in sorted(
            non_routine,
            key=lambda e: (e["event_severity_score"], e["filing_date"] or ""),
            reverse=True,
        )[:3]:
            signals.append(
                f"{ev['filing_date']} · Item {', '.join(ev['item_codes']) or '—'} · {ev['primary_category']} — "
                f"severity {ev['event_severity_score']} ({ev['alert_level']})."
            )

    return {
        "8k_filings_matched": len(events),
        "non_routine_event_count": len(non_routine),
        "routine_event_count": len(events) - len(non_routine),
        "material_event_count": len(material),
        "max_event_severity_score": max_score,
        "max_event_alert_level": alert_level_for_score(max_score),
        "company_risk_score": company_score,
        "alert_level": alert_level_for_score(company_score),
        "company_risk_breakdown": {
            "top_non_routine_event_score": top_score,
            "additional_non_routine_events_ge_50": additional,
            "repeat_bonus_per_event": COMPANY_REPEAT_BONUS,
            "repeat_bonus_cap": COMPANY_REPEAT_BONUS_CAP,
            "repeat_bonus": repeat_bonus,
            "raw_total": round_half_up(raw_company, 2),
            "final_score": company_score,
            "score_capped": raw_company > MAX_SCORE,
        },
        "category_counts": category_counts,
        "item_counts": item_counts,
        "latest_material_event": _compact_event_ref(latest_material) if latest_material else None,
        "summary_signals": signals[:8],
    }


def _market_summary(
    events_all: list[dict[str, Any]],
    events_out: list[dict[str, Any]],
    *,
    days: int,
    as_of: date,
    target_code: str,
    source_mode: str,
    total_matches: int,
    hits_scanned: int,
    search_truncated: bool,
    pages_scanned: int | None,
) -> dict[str, Any]:
    scores = [e["event_severity_score"] for e in events_all]
    max_score = max(scores) if scores else 0

    by_company: dict[str, dict[str, Any]] = {}
    for ev in events_all:
        cik = str(ev.get("cik") or "")
        entry = by_company.setdefault(
            cik,
            {
                "cik": cik,
                "company_name": ev.get("company_name"),
                "ticker": ev.get("ticker"),
                "event_count": 0,
                "max_event_severity_score": 0,
                "latest_filing_date": None,
            },
        )
        entry["event_count"] += 1
        entry["max_event_severity_score"] = max(entry["max_event_severity_score"], ev["event_severity_score"])
        if not entry["latest_filing_date"] or (ev["filing_date"] or "") > entry["latest_filing_date"]:
            entry["latest_filing_date"] = ev["filing_date"]

    top_companies = sorted(
        by_company.values(),
        key=lambda c: (c["max_event_severity_score"], c["event_count"], c["latest_filing_date"] or ""),
        reverse=True,
    )[:10]

    signals: list[str] = []
    if not events_all:
        signals.append(
            f"No Item {target_code} Form 8-K filings matched in the {days}-day window ending {as_of.isoformat()}."
        )
    else:
        signals.append(
            f"{len(events_all)} Item {target_code} Form 8-K filing(s) from {len(by_company)} company(ies) "
            f"in the {days}-day window ending {as_of.isoformat()}; highest event severity {max_score} "
            f"({alert_level_for_score(max_score)})."
        )
        for ev in sorted(
            events_all,
            key=lambda e: (e["event_severity_score"], e["filing_date"] or ""),
            reverse=True,
        )[:3]:
            ident = ev.get("ticker") or f"CIK {ev.get('cik')}"
            signals.append(
                f"{ev['filing_date']} · {ev.get('company_name')} ({ident}) · "
                f"Item {', '.join(ev['item_codes'])} — severity {ev['event_severity_score']} ({ev['alert_level']})."
            )

    return {
        "source_mode": source_mode,
        "total_matches": total_matches,
        "hits_scanned": hits_scanned,
        "search_truncated": search_truncated,
        "pages_scanned": pages_scanned,
        "events_matched": len(events_all),
        "events_returned": len(events_out),
        "events_truncated": len(events_out) < len(events_all),
        "companies_affected": len(by_company),
        "max_event_severity_score": max_score,
        "alert_level": alert_level_for_score(max_score),
        "top_companies": top_companies,
        "summary_signals": signals[:6],
    }


def _sort_events(events: list[dict[str, Any]], sort: str) -> list[dict[str, Any]]:
    if sort == "severity_desc":
        return sorted(
            events,
            key=lambda e: (e["event_severity_score"], e["filing_date"] or "", e["accession_number"] or ""),
            reverse=True,
        )
    if sort == "date_desc":
        return sorted(
            events,
            key=lambda e: (e["filing_date"] or "", e["acceptance_datetime"] or "", e["accession_number"] or ""),
            reverse=True,
        )
    raise InputError("`sort` must be `date_desc` or `severity_desc`.")


# --------------------------------------------------------------------------- #
# Core: POST /v1/company-events
# --------------------------------------------------------------------------- #
def company_events_core(
    sc: SourceClient,
    *,
    ticker: str | None = None,
    cik: str | None = None,
    days: int = 365,
    item_codes: Any = None,
    min_severity_score: int = 0,
    include_routine: bool = True,
    include_amendments: bool = True,
    sort: str = "date_desc",
    limit: int = 25,
    as_of: Any = None,
) -> dict[str, Any]:
    if sort not in ("date_desc", "severity_desc"):
        raise InputError("`sort` must be `date_desc` or `severity_desc`.")
    filter_codes = normalize_item_filter(item_codes)
    as_of_date = parse_as_of(as_of)
    start_date = as_of_date - timedelta(days=days)

    resolved = resolve_identifier(sc, ticker=ticker, cik=cik)
    subs = sc.submissions(resolved["cik"])
    company = _company_from_submissions(subs, resolved)

    rows = _subscription_rows(subs)
    forms_8k = [r for r in rows if str(r.get("form") or "").upper().startswith("8-K")]
    all_dates = [d for d in (_parse_iso_date(r.get("filingDate")) for r in rows) if d is not None]
    oldest_filing = min(all_dates).isoformat() if all_dates else None

    filings_8k_in_window = 0
    matched: list[dict[str, Any]] = []
    for row in forms_8k:
        fdate = _parse_iso_date(row.get("filingDate"))
        if fdate is None or fdate < start_date or fdate > as_of_date:
            continue
        filings_8k_in_window += 1
        form = str(row.get("form") or "")
        if not include_amendments and form.upper().endswith("/A"):
            continue
        codes = normalize_item_codes(row.get("items"))
        if filter_codes is not None and not (set(codes) & set(filter_codes)):
            continue
        event = _event_from_row(row, company["cik"])
        if not include_routine and event["is_routine"]:
            continue
        if event["event_severity_score"] < min_severity_score:
            continue
        matched.append(event)

    matched = _sort_events(matched, sort)
    events_out = matched[:limit]
    summary = _company_summary(matched, days, as_of_date)
    summary["events_returned"] = len(events_out)
    summary["events_truncated"] = len(events_out) < len(matched)

    return {
        "query": {
            "ticker": resolved.get("ticker") or company.get("ticker"),
            "cik": company["cik"],
            "days": days,
            "item_codes": filter_codes,
            "min_severity_score": min_severity_score,
            "include_routine": include_routine,
            "include_amendments": include_amendments,
            "sort": sort,
            "limit": limit,
            "as_of": as_of_date.isoformat(),
            "window_start": start_date.isoformat(),
            "window_end": as_of_date.isoformat(),
        },
        "company": company,
        "summary": summary,
        "events": events_out,
        "scoring_model": scoring_model(),
        "evidence": {
            "sources_checked": ["sec_edgar_submissions"],
            "sources_failed": [],
            "source_errors": {},
            "partial": False,
            "resolved_by": resolved.get("resolved_by"),
            "tickers_requests": sc.tickers_requests,
            "submissions_requests": sc.submissions_requests,
            "efts_requests": sc.efts_requests,
            "filings_scope": "filings.recent",
            "filings_in_scope": len(rows),
            "8k_filings_in_scope": len(forms_8k),
            "oldest_filing_date_in_scope": oldest_filing,
            "8k_filings_in_window": filings_8k_in_window,
            "window_covers_scope": bool(oldest_filing is None or start_date.isoformat() >= str(oldest_filing)),
        },
        "disclaimer": DISCLAIMER,
    }


# --------------------------------------------------------------------------- #
# Shared market-wide / company-scoped item scan (cyber 1.05, exec 5.02)
# --------------------------------------------------------------------------- #
def _scan_market(
    sc: SourceClient,
    *,
    query: str,
    target_code: str,
    days: int,
    as_of_date: date,
    include_amendments: bool,
    min_severity_score: int,
    sort: str,
    limit: int,
    max_pages: int = EFTS_MAX_PAGES,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], dict[str, Any]]:
    start_date = as_of_date - timedelta(days=days)
    hits_all: list[dict[str, Any]] = []
    total = 0
    pages = 0
    from_ = 0
    while pages < max_pages:
        page = sc.efts_search(
            query,
            start_date.isoformat(),
            as_of_date.isoformat(),
            forms="8-K",
            from_=from_,
        )
        pages += 1
        total = int(page.get("total") or 0)
        hits = page.get("hits") or []
        if not hits:
            break
        hits_all.extend(hits)
        from_ += len(hits)
        if len(hits_all) >= total:
            break

    matched: list[dict[str, Any]] = []
    for hit in hits_all:
        form = str(hit.get("form") or "")
        if not form.upper().startswith("8-K"):
            continue
        fdate = _parse_iso_date(hit.get("filingDate"))
        if fdate is None or fdate < start_date or fdate > as_of_date:
            continue
        codes = normalize_item_codes(hit.get("items"))
        if target_code not in codes:
            continue
        if not include_amendments and form.upper().endswith("/A"):
            continue
        if not hit.get("cik"):
            continue
        event = _event_from_row(hit, hit["cik"])
        if event["event_severity_score"] < min_severity_score:
            continue
        matched.append(_flat_event(event, _company_slim_from_hit(hit)))

    matched = _sort_events(matched, sort)
    events_out = matched[:limit]
    meta = {
        "total_matches": total,
        "hits_scanned": len(hits_all),
        "search_truncated": total > len(hits_all),
        "pages_scanned": pages,
    }
    return matched, events_out, meta


def _scan_company_item(
    sc: SourceClient,
    *,
    ticker: str | None,
    cik: str | None,
    target_code: str,
    days: int,
    as_of_date: date,
    include_amendments: bool,
    min_severity_score: int,
    sort: str,
    limit: int,
) -> tuple[dict[str, Any], list[dict[str, Any]], list[dict[str, Any]], dict[str, Any], dict[str, Any]]:
    start_date = as_of_date - timedelta(days=days)
    resolved = resolve_identifier(sc, ticker=ticker, cik=cik)
    subs = sc.submissions(resolved["cik"])
    company = _company_from_submissions(subs, resolved)
    rows = _subscription_rows(subs)
    forms_8k = [r for r in rows if str(r.get("form") or "").upper().startswith("8-K")]
    all_dates = [d for d in (_parse_iso_date(r.get("filingDate")) for r in rows) if d is not None]
    oldest_filing = min(all_dates).isoformat() if all_dates else None

    slim = _company_slim_from_payload(company)
    forms_in_window = 0
    matched: list[dict[str, Any]] = []
    for row in forms_8k:
        fdate = _parse_iso_date(row.get("filingDate"))
        if fdate is None or fdate < start_date or fdate > as_of_date:
            continue
        forms_in_window += 1
        form = str(row.get("form") or "")
        if not include_amendments and form.upper().endswith("/A"):
            continue
        codes = normalize_item_codes(row.get("items"))
        if target_code not in codes:
            continue
        event = _event_from_row(row, company["cik"])
        if event["event_severity_score"] < min_severity_score:
            continue
        matched.append(_flat_event(event, slim))

    matched = _sort_events(matched, sort)
    events_out = matched[:limit]
    meta = {
        "filings_scope": "filings.recent",
        "filings_in_scope": len(rows),
        "8k_filings_in_scope": len(forms_8k),
        "oldest_filing_date_in_scope": oldest_filing,
        "8k_filings_in_window": forms_in_window,
        "window_covers_scope": bool(oldest_filing is None or start_date.isoformat() >= str(oldest_filing)),
    }
    return company, matched, events_out, meta, {"resolved_by": resolved.get("resolved_by")}


def _item_scan_core(
    sc: SourceClient,
    *,
    target_code: str,
    query: str,
    ticker: str | None,
    cik: str | None,
    days: int,
    min_severity_score: int,
    include_amendments: bool,
    sort: str,
    limit: int,
    as_of: Any,
) -> dict[str, Any]:
    if sort not in ("date_desc", "severity_desc"):
        raise InputError("`sort` must be `date_desc` or `severity_desc`.")
    as_of_date = parse_as_of(as_of)
    start_date = as_of_date - timedelta(days=days)
    company_scoped = bool(
        (ticker is not None and str(ticker).strip()) or (cik is not None and str(cik).strip())
    )

    company: dict[str, Any] | None = None
    if company_scoped:
        company, matched, events_out, meta, extra = _scan_company_item(
            sc,
            ticker=ticker,
            cik=cik,
            target_code=target_code,
            days=days,
            as_of_date=as_of_date,
            include_amendments=include_amendments,
            min_severity_score=min_severity_score,
            sort=sort,
            limit=limit,
        )
        source_mode = "company_filings"
        summary = _market_summary(
            matched,
            events_out,
            days=days,
            as_of=as_of_date,
            target_code=target_code,
            source_mode=source_mode,
            total_matches=len(matched),
            hits_scanned=len(matched),
            search_truncated=False,
            pages_scanned=None,
        )
        evidence = {
            "sources_checked": ["sec_edgar_submissions"],
            "sources_failed": [],
            "source_errors": {},
            "partial": False,
            "resolved_by": extra.get("resolved_by"),
            "tickers_requests": sc.tickers_requests,
            "submissions_requests": sc.submissions_requests,
            "efts_requests": sc.efts_requests,
            **meta,
        }
    else:
        matched, events_out, meta = _scan_market(
            sc,
            query=query,
            target_code=target_code,
            days=days,
            as_of_date=as_of_date,
            include_amendments=include_amendments,
            min_severity_score=min_severity_score,
            sort=sort,
            limit=limit,
        )
        source_mode = "edgar_full_text_search"
        summary = _market_summary(
            matched,
            events_out,
            days=days,
            as_of=as_of_date,
            target_code=target_code,
            source_mode=source_mode,
            total_matches=meta["total_matches"],
            hits_scanned=meta["hits_scanned"],
            search_truncated=meta["search_truncated"],
            pages_scanned=meta["pages_scanned"],
        )
        evidence = {
            "sources_checked": ["sec_edgar_full_text_search"],
            "sources_failed": [],
            "source_errors": {},
            "partial": False,
            "tickers_requests": sc.tickers_requests,
            "submissions_requests": sc.submissions_requests,
            "efts_requests": sc.efts_requests,
            "efts_query": query,
            "efts_forms": "8-K",
            "efts_page_size": 100,
            "efts_max_pages": EFTS_MAX_PAGES,
            "efts_total_matches": meta["total_matches"],
            "efts_hits_scanned": meta["hits_scanned"],
            "efts_pages_scanned": meta["pages_scanned"],
            "search_truncated": meta["search_truncated"],
        }

    return {
        "query": {
            "ticker": (company.get("ticker") if company else None)
            or ((ticker or "").strip().upper() or None),
            "cik": company["cik"] if company else (str(cik).strip() if cik else None),
            "item_code": target_code,
            "scope": "company" if company_scoped else "market",
            "days": days,
            "min_severity_score": min_severity_score,
            "include_amendments": include_amendments,
            "sort": sort,
            "limit": limit,
            "as_of": as_of_date.isoformat(),
            "window_start": start_date.isoformat(),
            "window_end": as_of_date.isoformat(),
        },
        "company": company,
        "summary": summary,
        **({"events": events_out, "events_truncated": len(events_out) < len(matched)}),
        "scoring_model": scoring_model(),
        "evidence": evidence,
        "disclaimer": DISCLAIMER,
    }


def cyber_incidents_core(
    sc: SourceClient,
    *,
    ticker: str | None = None,
    cik: str | None = None,
    days: int = 90,
    min_severity_score: int = 0,
    include_amendments: bool = True,
    sort: str = "date_desc",
    limit: int = 25,
    as_of: Any = None,
) -> dict[str, Any]:
    return _item_scan_core(
        sc,
        target_code="1.05",
        query='"Item 1.05"',
        ticker=ticker,
        cik=cik,
        days=days,
        min_severity_score=min_severity_score,
        include_amendments=include_amendments,
        sort=sort,
        limit=limit,
        as_of=as_of,
    )


def executive_changes_core(
    sc: SourceClient,
    *,
    ticker: str | None = None,
    cik: str | None = None,
    days: int = 14,
    min_severity_score: int = 0,
    include_amendments: bool = True,
    sort: str = "date_desc",
    limit: int = 25,
    as_of: Any = None,
) -> dict[str, Any]:
    return _item_scan_core(
        sc,
        target_code="5.02",
        query='"Item 5.02"',
        ticker=ticker,
        cik=cik,
        days=days,
        min_severity_score=min_severity_score,
        include_amendments=include_amendments,
        sort=sort,
        limit=limit,
        as_of=as_of,
    )
