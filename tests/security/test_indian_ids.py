"""PAN, UPI, Aadhaar and one-time codes are hidden without the Rust extension."""

from __future__ import annotations

import time

import pytest

from ultron.security import indian_ids
from ultron.security.boundary import BoundaryGuard
from ultron.security.scanner import PIIScanner
from ultron.server.ultron_safety import redact

# 2341 2341 2346 passes the Verhoeff check; it is a made-up number.
AADHAAR = "234123412346"


def test_the_check_digit():
    assert indian_ids.verhoeff(AADHAAR)
    assert not indian_ids.verhoeff("234123412340")


@pytest.mark.parametrize(
    "text, secret",
    [
        ("My PAN is ABCPL1234C ok", "ABCPL1234C"),
        ("pan card abcpl1234c", "abcpl1234c"),
        ("send to rahul.k@okaxis please", "rahul.k@okaxis"),
        ("9876543210@ybl", "9876543210@ybl"),
        ("upi id: someone@newbank", "someone@newbank"),
        ("aadhaar 2341 2341 2346", "2341 2341 2346"),
        ("2341-2341-2340 is mine", "2341-2341-2340"),
        (f"number {AADHAAR}.", AADHAAR),
        ("mera adhar number 123412341234 hai", "123412341234"),
        ("आधार 2341 2341 2346", "2341 2341 2346"),
        ("482913 is your OTP", "482913"),
        ("482 913 is your verification code", "482 913"),
        ("OTP hai 482913", "482913"),
        ("ओटीपी 482913", "482913"),
        ("UPI PIN 4821", "4821"),
    ],
)
def test_hidden_everywhere(text, secret):
    assert secret not in indian_ids.scrub(text)
    assert secret not in redact(text)
    assert secret not in PIIScanner().redact(text)
    assert PIIScanner().scan(text).findings


@pytest.mark.parametrize(
    "text",
    [
        "mail me at rahul@gmail.com",
        "rahul@paytm.com wrote",
        "order 123456789012 shipped",  # 12 digits starting with 1
        "call 9876543210",
        "the year 2026, 1500 rupees",
        "HELLO WORLD ABCDE",
        "the pan is hot",
        "pay ₹45,000 today",
        "video is 1080 1920 pixels",
        "",
    ],
)
def test_ordinary_text_is_left_alone(text):
    assert indian_ids.scrub(text) == text


def test_long_text_is_quick():
    text = "a1." * 40_000 + "@" + "2341 " * 20_000 + "pan is " * 10_000
    began = time.perf_counter()
    indian_ids.scrub(text)
    assert time.perf_counter() - began < 3


def test_the_boundary_guard_hides_them_and_its_alert_does_too():
    events = []

    class Bus:
        def publish(self, kind, data):
            events.append(data)

    guard = BoundaryGuard(bus=Bus())
    out = guard.scan_outbound("pay rahul@okaxis, PAN ABCPL1234C", "cloud")
    assert "rahul@okaxis" not in out and "ABCPL1234C" not in out
    assert "ABCPL1234C" not in events[0]["content_preview"]


def test_what_the_user_says_is_hidden_before_the_cloud(monkeypatch):
    from ultron.server import ultron_brain as brain

    sent = {}

    class Reply:
        def raise_for_status(self): ...
        def json(self):
            return {"choices": [{"message": {"content": "ok"}}]}

    def post(url, json, headers, timeout):
        sent.update(json)
        return Reply()

    monkeypatch.setattr(brain.httpx, "post", post)
    said = "my card 4111 1111 1111 1111, upi rahul@ybl, aadhaar 2341 2341 2346"
    brain._chat([{"role": "user", "content": said}], tools=False)
    text = sent["messages"][-1]["content"]
    for secret in ("4111", "rahul@ybl", "2341"):
        assert secret not in text


def test_the_rules_for_the_ai_are_not_mangled():
    from ultron.server import ultron_brain as brain

    assert redact(brain._guard_prompt()) == brain._guard_prompt()
