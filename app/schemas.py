"""Request models (Pydantic v2) for the SEC EDGAR 8-K Material Event API."""

from __future__ import annotations

import re
from datetime import date
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

_CIK_INPUT_RE = re.compile(r"^(?:CIK)?\s*\d{1,10}$", re.IGNORECASE)


def _clean_ticker(value: Any) -> Any:
    if value is None:
        return None
    text = str(value).strip().upper()
    if not text:
        return None
    if len(text) > 20:
        raise ValueError("`ticker` is too long (max 20 characters).")
    return text


def _clean_cik(value: Any) -> Any:
    if value is None:
        return None
    text = str(value).strip()
    if not text:
        return None
    if not _CIK_INPUT_RE.match(text):
        raise ValueError("`cik` must be 1–10 digits (optionally prefixed with CIK), e.g. `320193`.")
    digits = re.sub(r"\D", "", text).lstrip("0") or "0"
    if len(digits) > 10:
        raise ValueError("`cik` has too many digits.")
    return digits.zfill(10)


def _to_item_list(value: Any) -> Any:
    if value is None:
        return None
    if isinstance(value, str):
        parts = [p.strip() for p in re.split(r"[,;\n]+", value) if p.strip()]
        return parts or None
    return value


class CompanyEventsRequest(BaseModel):
    model_config = ConfigDict(
        extra="ignore",
        json_schema_extra={
            "examples": [
                {
                    "summary": "Apple 8-K events, last 2 years, most recent first",
                    "value": {"ticker": "AAPL", "days": 730, "limit": 10},
                },
                {
                    "summary": "Only material cyber incidents (Item 1.05) for United Natural Foods by CIK",
                    "value": {"cik": "1020859", "days": 1825, "item_codes": ["1.05"], "sort": "severity_desc"},
                },
                {
                    "summary": "High-severity non-routine events only, backtested as of a past date",
                    "value": {
                        "ticker": "UNFI",
                        "days": 90,
                        "min_severity_score": 60,
                        "include_routine": False,
                        "as_of": "2026-12-23",
                    },
                },
            ]
        },
    )

    ticker: str | None = Field(
        None,
        max_length=20,
        description="SEC ticker (e.g. `AAPL`, `BRK-B`). Required unless `cik` is supplied. Case-insensitive.",
    )
    cik: str | None = Field(
        None,
        max_length=20,
        description="SEC Central Index Key (digits or zero-padded 10 digits, e.g. `320193` / `0000320193`). Required unless `ticker` is supplied.",
    )
    days: int = Field(
        365,
        ge=1,
        le=1825,
        description="Look-back window in days ending on `as_of` (default 365; max 1825 = 5 years).",
    )
    item_codes: list[str] | str | None = Field(
        None,
        description="Keep only 8-K filings whose structured items include ANY of these Form 8-K item codes (e.g. `[\"1.05\",\"5.02\"]`; a comma-separated string is accepted too).",
    )
    min_severity_score: int = Field(
        0,
        ge=0,
        le=100,
        description="Keep only events with `event_severity_score >= min_severity_score` (0–100, default 0).",
    )
    include_routine: bool = Field(
        True,
        description="Include routine items (2.02 earnings, 5.07 votes, 7.01 Reg FD, 8.01 other events, 9.01 exhibits, 6.01/6.05 ABS). Set false for non-routine events only.",
    )
    include_amendments: bool = Field(True, description="Include Form 8-K/A amendments (default true).")
    sort: str = Field(
        "date_desc",
        description="`date_desc` (most recent first, default) or `severity_desc` (highest event_severity_score first).",
    )
    limit: int = Field(25, ge=1, le=100, description="Maximum events to return (default 25, max 100). Summary always covers all matched events.")
    as_of: date | None = Field(
        None,
        description="End date of the look-back window (YYYY-MM-DD, default: today UTC). Useful for reproducible backtests.",
    )

    @field_validator("ticker", mode="before")
    @classmethod
    def _ticker(cls, v: Any) -> Any:
        return _clean_ticker(v)

    @field_validator("cik", mode="before")
    @classmethod
    def _cik(cls, v: Any) -> Any:
        return _clean_cik(v)

    @field_validator("item_codes", mode="before")
    @classmethod
    def _items(cls, v: Any) -> Any:
        return _to_item_list(v)

    @field_validator("sort")
    @classmethod
    def _sort(cls, v: str) -> str:
        text = str(v or "").strip().lower()
        if text not in ("date_desc", "severity_desc"):
            raise ValueError("`sort` must be `date_desc` or `severity_desc`.")
        return text

    @model_validator(mode="after")
    def _need_identifier(self) -> "CompanyEventsRequest":
        if not self.ticker and not self.cik:
            raise ValueError("Either `ticker` or `cik` is required.")
        return self


class CyberIncidentsRequest(BaseModel):
    model_config = ConfigDict(
        extra="ignore",
        json_schema_extra={
            "examples": [
                {
                    "summary": "Market-wide Item 1.05 cyber-incident 8-Ks in the last 90 days",
                    "value": {"days": 90, "limit": 25},
                },
                {
                    "summary": "One company's cyber-incident 8-Ks (UNFI, last 2 years)",
                    "value": {"ticker": "UNFI", "days": 730},
                },
                {
                    "summary": "Market-wide scan as of a fixed date (reproducible backtest)",
                    "value": {"days": 90, "limit": 10, "as_of": "2026-12-23"},
                },
            ]
        },
    )

    ticker: str | None = Field(
        None,
        max_length=20,
        description="Optional. Narrow the scan to one company by SEC ticker. Omit both `ticker` and `cik` for a market-wide EDGAR full-text scan.",
    )
    cik: str | None = Field(
        None,
        max_length=20,
        description="Optional. Narrow the scan to one company by CIK (digits or 10-digit zero-padded).",
    )
    days: int = Field(90, ge=1, le=730, description="Look-back window in days ending on `as_of` (default 90; max 730).")
    min_severity_score: int = Field(0, ge=0, le=100, description="Keep only events with `event_severity_score >=` this value (default 0).")
    include_amendments: bool = Field(True, description="Include Form 8-K/A amendments (default true).")
    sort: str = Field("date_desc", description="`date_desc` (default) or `severity_desc`.")
    limit: int = Field(25, ge=1, le=100, description="Maximum events to return (default 25, max 100).")
    as_of: date | None = Field(None, description="End date of the look-back window (YYYY-MM-DD, default today UTC).")

    @field_validator("ticker", mode="before")
    @classmethod
    def _ticker(cls, v: Any) -> Any:
        return _clean_ticker(v)

    @field_validator("cik", mode="before")
    @classmethod
    def _cik(cls, v: Any) -> Any:
        return _clean_cik(v)

    @field_validator("sort")
    @classmethod
    def _sort(cls, v: str) -> str:
        text = str(v or "").strip().lower()
        if text not in ("date_desc", "severity_desc"):
            raise ValueError("`sort` must be `date_desc` or `severity_desc`.")
        return text


class ExecutiveChangesRequest(BaseModel):
    model_config = ConfigDict(
        extra="ignore",
        json_schema_extra={
            "examples": [
                {
                    "summary": "Market-wide Item 5.02 officer/director-change 8-Ks in the last 14 days",
                    "value": {"days": 14, "limit": 25},
                },
                {
                    "summary": "Apple's leadership-change 8-Ks (Item 5.02), last 2 years",
                    "value": {"ticker": "AAPL", "days": 730, "sort": "date_desc"},
                },
                {
                    "summary": "Market-wide scan as of a fixed date, highest severity first",
                    "value": {"days": 7, "limit": 10, "sort": "severity_desc", "as_of": "2026-12-23"},
                },
            ]
        },
    )

    ticker: str | None = Field(
        None,
        max_length=20,
        description="Optional. Narrow the scan to one company by SEC ticker. Omit both `ticker` and `cik` for a market-wide EDGAR full-text scan.",
    )
    cik: str | None = Field(
        None,
        max_length=20,
        description="Optional. Narrow the scan to one company by CIK (digits or 10-digit zero-padded).",
    )
    days: int = Field(14, ge=1, le=730, description="Look-back window in days ending on `as_of` (default 14; max 730).")
    min_severity_score: int = Field(0, ge=0, le=100, description="Keep only events with `event_severity_score >=` this value (default 0).")
    include_amendments: bool = Field(True, description="Include Form 8-K/A amendments (default true).")
    sort: str = Field("date_desc", description="`date_desc` (default) or `severity_desc`.")
    limit: int = Field(25, ge=1, le=100, description="Maximum events to return (default 25, max 100).")
    as_of: date | None = Field(None, description="End date of the look-back window (YYYY-MM-DD, default today UTC).")

    @field_validator("ticker", mode="before")
    @classmethod
    def _ticker(cls, v: Any) -> Any:
        return _clean_ticker(v)

    @field_validator("cik", mode="before")
    @classmethod
    def _cik(cls, v: Any) -> Any:
        return _clean_cik(v)

    @field_validator("sort")
    @classmethod
    def _sort(cls, v: str) -> str:
        text = str(v or "").strip().lower()
        if text not in ("date_desc", "severity_desc"):
            raise ValueError("`sort` must be `date_desc` or `severity_desc`.")
        return text
