#!/usr/bin/env python3
"""Collect compact live evidence for the weekly Ramp/Codex reliability audit."""

from __future__ import annotations

import json
import math
import re
from collections import Counter
from datetime import date, datetime, timezone
from typing import Any

import requests


RAMP_INDEX_URL = "https://ramp.com/data/ai-index"
RAMP_TOKEN_DATA_URL = f"{RAMP_INDEX_URL}/token-data"
RAMP_LEGACY_DATA_URL = f"{RAMP_INDEX_URL}/chart-data"
PUBLIC_REPORT_URL = "https://lbragolusi.github.io/openrouter-daily-chart/report.json"
SUPPORTED_PRICE_SERIES = {"openai", "anthropic", "blend"}


class EvidenceError(RuntimeError):
    """The live evidence could not be collected safely."""


def get_response(
    session: requests.Session,
    url: str,
    *,
    params: dict[str, str] | None = None,
    accept: str = "application/json",
) -> requests.Response:
    response = session.get(
        url,
        params=params,
        timeout=(10, 90),
        headers={
            "Accept": accept,
            "Referer": RAMP_INDEX_URL,
            "User-Agent": "OpenRouter-Ramp-Weekly-Audit/1.0",
            "Cache-Control": "no-cache",
        },
    )
    response.raise_for_status()
    return response


def parse_page(page: str) -> tuple[str, date]:
    version_match = re.search(
        r'\\"dataVersion\\":\\"([A-Za-z0-9_-]+)\\"', page
    ) or re.search(r'"dataVersion":"([A-Za-z0-9_-]+)"', page)
    if version_match is None:
        raise EvidenceError("Ramp page did not expose dataVersion.")

    week_match = re.search(
        r"In the week ending ([A-Z][a-z]+ \d{1,2}, \d{4}),", page
    )
    if week_match is None:
        raise EvidenceError("Ramp page did not expose its latest complete week.")
    try:
        latest_week = datetime.strptime(week_match.group(1), "%B %d, %Y").date()
    except ValueError as exc:
        raise EvidenceError("Ramp page exposed an invalid latest week.") from exc
    return version_match.group(1), latest_week


def summarize_volumes(payload: Any) -> dict[str, Any]:
    if not isinstance(payload, list):
        raise EvidenceError("Ramp tokenVolumes response is not a list.")
    dimensions = Counter(
        str(row.get("dimension_type", ""))
        for row in payload
        if isinstance(row, dict)
    )
    result: dict[str, Any] = {
        "row_count": len(payload),
        "dimension_counts": dict(sorted(dimensions.items())),
    }
    for metric in ("token_spend", "token_volume"):
        rows: list[dict[str, Any]] = []
        invalid_count = 0
        duplicate_count = 0
        seen: set[tuple[str, str, str]] = set()
        for row in payload:
            if (
                not isinstance(row, dict)
                or row.get("metric_key") != metric
                or row.get("period_grain") != "weekly"
                or row.get("dimension_type") != "maker"
            ):
                continue
            try:
                period_end = date.fromisoformat(str(row["period_end"]))
                maker = str(row["model_maker"]).strip().lower()
                series_key = str(row["series_key"]).strip().lower()
                value = float(row["metric_value"])
            except (KeyError, TypeError, ValueError):
                invalid_count += 1
                continue
            if not maker or not series_key or not math.isfinite(value) or value < 0:
                invalid_count += 1
                continue
            key = (period_end.isoformat(), maker, series_key)
            if key in seen:
                duplicate_count += 1
            seen.add(key)
            rows.append(
                {
                    "period_end": period_end,
                    "maker": maker,
                    "series_key": series_key,
                    "value": value,
                }
            )
        if not rows:
            raise EvidenceError(f"Ramp returned no maker-level {metric} rows.")
        latest = max(row["period_end"] for row in rows)
        latest_rows = [row for row in rows if row["period_end"] == latest]
        result[metric] = {
            "latest_week": latest.isoformat(),
            "latest_row_count": len(latest_rows),
            "latest_makers": sorted({row["maker"] for row in latest_rows}),
            "latest_value_sum": round(sum(row["value"] for row in latest_rows), 10),
            "invalid_row_count": invalid_count,
            "duplicate_row_count": duplicate_count,
        }
    return result


def summarize_prices(payload: Any) -> dict[str, Any]:
    if not isinstance(payload, list):
        raise EvidenceError("Ramp tokenPrices response is not a list.")
    values_by_date: dict[date, dict[str, float]] = {}
    invalid_count = 0
    duplicate_count = 0
    seen: set[tuple[date, str]] = set()
    for row in payload:
        if not isinstance(row, dict) or row.get("token_type") != "all_tokens":
            continue
        series = str(row.get("series_key", "")).strip().lower()
        if series not in SUPPORTED_PRICE_SERIES:
            continue
        try:
            usage_date = date.fromisoformat(str(row["usage_date"]))
            value = float(row["price_per_million"])
        except (KeyError, TypeError, ValueError):
            invalid_count += 1
            continue
        if not math.isfinite(value) or value < 0:
            invalid_count += 1
            continue
        key = (usage_date, series)
        if key in seen:
            duplicate_count += 1
        seen.add(key)
        values_by_date.setdefault(usage_date, {})[series] = value

    complete_dates = [
        day
        for day, values in values_by_date.items()
        if SUPPORTED_PRICE_SERIES.issubset(values)
    ]
    if not complete_dates:
        raise EvidenceError("Ramp returned no complete all-token price dates.")
    latest = max(complete_dates)
    return {
        "row_count": len(payload),
        "latest_complete_date": latest.isoformat(),
        "latest_values": {
            key: round(values_by_date[latest][key], 10)
            for key in sorted(SUPPORTED_PRICE_SERIES)
        },
        "invalid_row_count": invalid_count,
        "duplicate_row_count": duplicate_count,
    }


def collect_endpoint(
    session: requests.Session, base_url: str, version: str
) -> dict[str, Any]:
    volumes_response = get_response(
        session, f"{base_url}/tokenVolumes", params={"version": version}
    )
    prices_response = get_response(
        session, f"{base_url}/tokenPrices", params={"version": version}
    )
    return {
        "base_url": base_url,
        "token_volumes": summarize_volumes(volumes_response.json()),
        "token_prices": summarize_prices(prices_response.json()),
    }


def main() -> int:
    collected_at = datetime.now(timezone.utc)
    with requests.Session() as session:
        page_response = get_response(
            session,
            RAMP_INDEX_URL,
            accept="text/html,application/xhtml+xml",
        )
        version, page_latest_week = parse_page(page_response.text)
        current_endpoint = collect_endpoint(session, RAMP_TOKEN_DATA_URL, version)
        try:
            legacy_endpoint: dict[str, Any] = collect_endpoint(
                session, RAMP_LEGACY_DATA_URL, version
            )
        except (EvidenceError, requests.RequestException, ValueError) as exc:
            legacy_endpoint = {"base_url": RAMP_LEGACY_DATA_URL, "error": str(exc)}

        report_response = get_response(
            session,
            PUBLIC_REPORT_URL,
            params={"audit": collected_at.strftime("%Y%m%d%H%M%S")},
        )
        public_report = report_response.json()
        if not isinstance(public_report, dict):
            raise EvidenceError("Public report metadata is not an object.")

    evidence = {
        "collected_at_utc": collected_at.isoformat(timespec="seconds"),
        "ramp_page": {
            "url": RAMP_INDEX_URL,
            "data_version": version,
            "latest_complete_week": page_latest_week.isoformat(),
            "latest_week_age_days": (collected_at.date() - page_latest_week).days,
        },
        "current_endpoint": current_endpoint,
        "legacy_endpoint": legacy_endpoint,
        "public_report": {
            "url": PUBLIC_REPORT_URL,
            "ramp_latest_week_end": public_report.get("ramp_latest_week_end"),
            "ramp_token_price_date": public_report.get("ramp_token_price_date"),
            "generated_at_utc": public_report.get("generated_at_utc"),
        },
    }
    print(json.dumps(evidence, separators=(",", ":"), sort_keys=True))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (EvidenceError, requests.RequestException, ValueError) as exc:
        print(f"ERROR: {exc}")
        raise SystemExit(1)
