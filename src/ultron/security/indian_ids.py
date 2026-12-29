"""PAN, UPI IDs, Aadhaar-format numbers and spoken/written OTPs, in plain Python.

The Rust scanner does not know these, so this always runs next to it: with the
extension, without it, on every platform. No imports beyond ``re``.
"""

from __future__ import annotations

import re
from collections.abc import Iterator

# AAAPL1234C: the 4th letter is the holder type (P person, C company, ...).
_PAN = re.compile(
    r"(?<![A-Za-z0-9])[A-Z]{3}[ABCFGHJLPTK][A-Z]\d{4}[A-Z](?![A-Za-z0-9])"
)
# Lower case ("my pan is abcpl1234c") only when the text says it is a PAN.
_PAN_LABELLED = re.compile(
    r"(\bpan\b(?:\s*(?:card|number|no\.?|is|:|-|=|hai|ka))*\s*)"
    r"([a-z]{5}[ -]?\d{4}[ -]?[a-z])(?![a-z0-9])",
    re.I,
)

# The bank half of a UPI ID. It has no dot, which is what tells it from an email.
_UPI_HANDLES = (
    "upi|ybl|ibl|axl|apl|yapl|rapl|okaxis|okhdfcbank|okicici|oksbi|paytm|ptaxis|"
    "ptyes|ptsbi|pthdfc|pz|waaxis|wahdfcbank|waicici|wasbi|axisb|axisbank|barodampay|"
    "boi|cnrb|cboi|citi|dbs|dlb|fam|fbl|federal|freecharge|hdfcbank|hdfcbankjd|hsbc|"
    "icici|idbi|idfcbank|idfcfirst|ikwik|indianbank|indus|jio|jupiteraxis|kbl|kotak|"
    "kvb|mahb|naviaxis|obc|payzapp|pingpay|pnb|psb|rbl|sbi|sib|slc|superyes|tapicici|"
    "timecosmos|uco|unionbank|uboi|yesbank|yesg|yespay|abfspay|airtel|postbank"
)
_UPI = re.compile(
    rf"(?<![A-Za-z0-9._-])[A-Za-z0-9][A-Za-z0-9._-]{{1,255}}@(?:{_UPI_HANDLES})"
    r"(?![A-Za-z0-9_-]|\.[A-Za-z0-9])",
    re.I,
)
# Any other handle, when the words next to it say what it is.
_UPI_LABELLED = re.compile(
    r"(\b(?:upi|vpa|bhim)\b(?:\s*(?:id|address|is|:|-|=|hai|ka))*\s*)"
    r"([A-Za-z0-9._-]{2,256}@[A-Za-z][A-Za-z0-9]{1,63})(?![A-Za-z0-9_-]|\.[A-Za-z0-9])",
    re.I,
)

# 12 digits, never starting with 0 or 1. Grouped 4-4-4 is always hidden; a plain
# run is hidden when its check digit fits or the text calls it an Aadhaar.
_AADHAAR_GROUPED = re.compile(
    r"(?<![\d.])(?<!\d[ -])[2-9]\d{3}([ -])\d{4}\1\d{4}(?![ -]?\d)"
)
_AADHAAR_PLAIN = re.compile(r"(?<![\w.])[2-9]\d{11}(?!\w)")
_AADHAAR_LABELLED = re.compile(
    r"(\b(?:aa?dh?aa?r|uidai?|vid)\b[^\d\n]{0,24})(\d(?:[ -]?\d){11})(?!\d)|"
    r"((?:आधार)[^\d\n]{0,24})(\d(?:[ -]?\d){11})(?!\d)",
    re.I,
)

# The number first, its name after: "482913 is your OTP". The other order is
# handled by server.ultron_safety.
_CODE_FIRST = re.compile(
    r"(?<![\d.,₹$-])(\d{3}[ -]?\d{3}|\d{4,8})(?![\d]|[.,]\d)"
    r"(?=\s*(?:is|as|:|-|hai|है)?\s*(?:your|the|my|aapka|apka|आपका)?\s*"
    r"(?:[A-Za-z]{2,20}\s+){0,2}"
    r"(?:otp|one[- ]time (?:password|passcode|code)|verification code|security code|"
    r"login code|(?:upi|atm|card)[ -]?pin|ओटीपी)\b)",
    re.I,
)
_CODE_AFTER = re.compile(
    r"(\b(?:otp|one[- ]time (?:password|passcode|code)|verification code|"
    r"(?:upi|atm|card|m)[ -]?pin|cvv|cvc)\b[^\d\n]{0,16})"
    r"(\d{3}[ -]\d{3}|\d{3,8})(?!\d)|((?:ओटीपी|पिन)[^\d\n]{0,16})(\d{3,8})(?!\d)",
    re.I,
)

_D = (
    (0, 1, 2, 3, 4, 5, 6, 7, 8, 9),
    (1, 2, 3, 4, 0, 6, 7, 8, 9, 5),
    (2, 3, 4, 0, 1, 7, 8, 9, 5, 6),
    (3, 4, 0, 1, 2, 8, 9, 5, 6, 7),
    (4, 0, 1, 2, 3, 9, 5, 6, 7, 8),
    (5, 9, 8, 7, 6, 0, 4, 3, 2, 1),
    (6, 5, 9, 8, 7, 1, 0, 4, 3, 2),
    (7, 6, 5, 9, 8, 2, 1, 0, 4, 3),
    (8, 7, 6, 5, 9, 3, 2, 1, 0, 4),
    (9, 8, 7, 6, 5, 4, 3, 2, 1, 0),
)
_P = (
    (0, 1, 2, 3, 4, 5, 6, 7, 8, 9),
    (1, 5, 7, 6, 2, 8, 3, 0, 9, 4),
    (5, 8, 0, 3, 7, 9, 6, 1, 4, 2),
    (8, 9, 1, 6, 0, 4, 3, 5, 2, 7),
    (9, 4, 5, 3, 1, 2, 6, 8, 7, 0),
    (4, 2, 8, 6, 5, 7, 3, 9, 0, 1),
    (2, 7, 9, 3, 8, 0, 6, 4, 1, 5),
    (7, 0, 4, 6, 9, 1, 3, 2, 5, 8),
)


def verhoeff(digits: str) -> bool:
    """True when the last digit is the Verhoeff check digit Aadhaar uses."""
    c = 0
    for i, ch in enumerate(reversed(digits)):
        c = _D[c][_P[i % 8][int(ch)]]
    return c == 0


def spans(text: str) -> Iterator[tuple[str, int, int]]:
    """``(kind, start, end)`` of everything found; spans may touch or overlap."""
    if not text:
        return
    for m in _PAN.finditer(text):
        yield "in_pan", *m.span()
    for m in _PAN_LABELLED.finditer(text):
        yield "in_pan", *m.span(2)
    if "@" in text:
        for m in _UPI.finditer(text):
            yield "upi_id", *m.span()
        for m in _UPI_LABELLED.finditer(text):
            yield "upi_id", *m.span(2)
    for m in _AADHAAR_GROUPED.finditer(text):
        yield "aadhaar", *m.span()
    for m in _AADHAAR_PLAIN.finditer(text):
        if verhoeff(m.group(0)):
            yield "aadhaar", *m.span()
    for m in _AADHAAR_LABELLED.finditer(text):
        yield "aadhaar", *m.span(2 if m.group(2) else 4)
    for m in _CODE_FIRST.finditer(text):
        yield "one_time_code", *m.span(1)
    for m in _CODE_AFTER.finditer(text):
        yield "one_time_code", *m.span(2 if m.group(2) else 4)


def merged(text: str) -> list[tuple[str, int, int]]:
    """Non-overlapping spans, left to right."""
    out: list[tuple[str, int, int]] = []
    for kind, start, end in sorted(spans(text), key=lambda s: (s[1], -s[2])):
        if out and start < out[-1][2]:
            if end > out[-1][2]:
                out[-1] = (out[-1][0], out[-1][1], end)
            continue
        out.append((kind, start, end))
    return out


def scrub(text: str, marker: str | None = None) -> str:
    """Replace everything found with *marker*, or ``[REDACTED:<kind>]``."""
    found = merged(text)
    if not found:
        return text
    parts, at = [], 0
    for kind, start, end in found:
        parts += [text[at:start], marker or f"[REDACTED:{kind}]"]
        at = end
    parts.append(text[at:])
    return "".join(parts)


__all__ = ["merged", "scrub", "spans", "verhoeff"]
