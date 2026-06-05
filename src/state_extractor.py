"""Conservative US state extraction and validation."""

from __future__ import annotations

import re

US_STATES: dict[str, str] = {
    "alabama": "AL",
    "alaska": "AK",
    "arizona": "AZ",
    "arkansas": "AR",
    "california": "CA",
    "colorado": "CO",
    "connecticut": "CT",
    "delaware": "DE",
    "florida": "FL",
    "georgia": "GA",
    "hawaii": "HI",
    "idaho": "ID",
    "illinois": "IL",
    "indiana": "IN",
    "iowa": "IA",
    "kansas": "KS",
    "kentucky": "KY",
    "louisiana": "LA",
    "maine": "ME",
    "maryland": "MD",
    "massachusetts": "MA",
    "michigan": "MI",
    "minnesota": "MN",
    "mississippi": "MS",
    "missouri": "MO",
    "montana": "MT",
    "nebraska": "NE",
    "nevada": "NV",
    "new hampshire": "NH",
    "new jersey": "NJ",
    "new mexico": "NM",
    "new york": "NY",
    "north carolina": "NC",
    "north dakota": "ND",
    "ohio": "OH",
    "oklahoma": "OK",
    "oregon": "OR",
    "pennsylvania": "PA",
    "rhode island": "RI",
    "south carolina": "SC",
    "south dakota": "SD",
    "tennessee": "TN",
    "texas": "TX",
    "utah": "UT",
    "vermont": "VT",
    "virginia": "VA",
    "washington": "WA",
    "west virginia": "WV",
    "wisconsin": "WI",
    "wyoming": "WY",
}

STATE_CODES = set(US_STATES.values())
AMBIGUOUS_CODES = {"IN", "OR", "ME", "HI", "NO"}
CITY_HINTS = {
    "detroit": "MI",
    "tampa bay": "FL",
    "san diego": "CA",
    "buffalo": "NY",
    "boulder": "CO",
}


def validate_state_code(state: str | None) -> str:
    code = str(state or "").strip().upper()
    if code in STATE_CODES:
        return code
    return ""


def extract_state(text: str) -> tuple[str, float]:
    """Return a state code only for explicit or highly distinctive evidence."""
    original = str(text or "")
    lowered = original.lower()
    evidence: list[tuple[str, float]] = []

    for name, code in sorted(US_STATES.items(), key=lambda item: len(item[0]), reverse=True):
        matches = re.findall(rf"\b{re.escape(name)}\b", lowered)
        evidence.extend((code, 0.95) for _ in matches)

    for city, code in CITY_HINTS.items():
        matches = re.findall(rf"\b{re.escape(city)}\b", lowered)
        evidence.extend((code, 0.86) for _ in matches)

    for code in STATE_CODES:
        if code in AMBIGUOUS_CODES:
            continue
        matches = re.findall(rf"(?<![A-Z]){code}(?![A-Z])", original)
        evidence.extend((code, 0.9) for _ in matches)

    if evidence:
        counts: dict[str, int] = {}
        confidences: dict[str, float] = {}
        for code, confidence in evidence:
            counts[code] = counts.get(code, 0) + 1
            confidences[code] = max(confidences.get(code, 0.0), confidence)
        ranked = sorted(counts.items(), key=lambda item: item[1], reverse=True)
        if len(ranked) == 1 or ranked[0][1] > ranked[1][1]:
            winner = ranked[0][0]
            return winner, confidences[winner]
        return "", 0.0

    return "", 0.0
