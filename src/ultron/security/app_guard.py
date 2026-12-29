"""Banking, payment, trading and password-manager apps: Ultron never drives them.

The same rule as Pilot on Android (PilotRules.kt), for this PC: by app name,
process, window title or website. It covers reading as well as clicking, since the
screen's words go to the AI. The user opens and uses these themselves.
"""

from __future__ import annotations

import re
from urllib.parse import urlparse

_NAMES = re.compile(
    r"\b(?:net ?|e-?|mobile ?|online ?|internet ?)?banking\b|"
    r"\b(?:\w+ )?bank(?: of \w+| ltd| limited)?\s*(?:[-|:·–—]|login|app|$)|"
    r"\bupi\b|\bbhim\b|paytm|phone ?pe\b|\bpaypal|google ?pay|\bgpay|samsung ?pay|"
    r"apple ?pay|amazon ?pay|\brazorpay|\bmobikwik|\bfreecharge|"
    r"\bcred\b(?= ?(?:app|club|$))|"
    r"\bstripe dashboard|\bwise\.com|\brevolut|\bvenmo|cash ?app\b|\bzelle\b|"
    r"\b(?:sbi|yono|hdfc|icici|kotak|idfc|axis bank|pnb|canara bank|chase|hsbc|"
    r"citibank|barclays|wells fargo|capital one|santander|monzo|starling)\b|"
    r"1password|bitwarden|last ?pass\b|kee ?pass|dashlane|nord ?pass|proton ?pass|"
    r"\benpass|robo ?form|password (?:manager|safe|vault)|credential manager|"
    r"\bauthenticator\b|\bauthy\b|"
    r"zerodha|\bgroww\b|upstox|angel ?one|robinhood|coinbase|binance|metamask|"
    r"\bcoindcx|wazirx|ledger live|crypto wallet",
    re.I,
)
# Websites, by their own name: any subdomain counts, a longer word does not.
_SITES = re.compile(
    r"(?:^|[.-])(?:[a-z0-9-]*bank(?:ing|ofindia|ofbaroda|ofamerica)?|[a-z0-9-]*netbanking|"
    r"onlinesbi|sbi|sbicard|hdfc|hdfcbank|hdfcsec|icici|icicidirect|axisbank|kotak|"
    r"idfcfirst|paytm|phonepe|paypal|razorpay|mobikwik|freecharge|cred|stripe|wise|"
    r"revolut|venmo|cash|chase|hsbc|citi|barclays|wellsfargo|capitalone|santander|"
    r"monzo|1password|bitwarden|lastpass|dashlane|nordpass|enpass|roboform|zerodha|"
    r"groww|upstox|angelone|robinhood|coinbase|binance|metamask|coindcx|wazirx)"
    r"\.(?:com|co|in|net|org|club|app|io|eu|us|me|bank|gov|tech|uk)(?:\.[a-z]{2})?$",
    re.I,
)
# Paths on hosts that are otherwise fine to open.
_PAGES = re.compile(
    r"^(?:pay\.google\.com|passwords\.google\.com|payments\.google\.com|"
    r"pay\.amazon\.\w+|vault\.[a-z0-9.-]+)$",
    re.I,
)

SAID = (
    "That's a banking, payment or password app, so I stay out of it: I don't read, "
    "click or type there. Please do that part yourself."
)


class GuardedAppError(RuntimeError):
    def __init__(self) -> None:
        super().__init__(SAID)


def blocked_name(*names: str | None) -> bool:
    """Whether an app name, process name or window title is off limits."""
    return any(bool(n) and _NAMES.search(str(n)) is not None for n in names)


def blocked_url(url: str | None) -> bool:
    if not url:
        return False
    host = (urlparse(url if "://" in url else f"https://{url}").hostname or "").lower()
    return bool(_SITES.search(host) or _PAGES.match(host))


def check_name(*names: str | None) -> None:
    if blocked_name(*names):
        raise GuardedAppError


def check_url(url: str | None) -> None:
    if blocked_url(url):
        raise GuardedAppError


__all__ = [
    "GuardedAppError",
    "SAID",
    "blocked_name",
    "blocked_url",
    "check_name",
    "check_url",
]
