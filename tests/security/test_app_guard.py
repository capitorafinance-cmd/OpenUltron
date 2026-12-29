"""Ultron stays out of banking, payment, trading and password apps on the PC."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from ultron.security.app_guard import GuardedAppError, blocked_name, blocked_url
from ultron.server import browser_control, pc_control


@pytest.mark.parametrize(
    "name",
    ["HDFC Bank - NetBanking - Google Chrome", "State Bank of India", "PhonePe",
     "Paytm", "Google Pay", "YONO SBI", "1Password", "Bitwarden", "KeePassXC",
     "Zerodha Kite", "PayPal: Send money", "Axis Bank", "ICICI", "Internet Banking"],
)  # fmt: skip
def test_blocked_names(name):
    assert blocked_name(name)


@pytest.mark.parametrize(
    "name",
    ["Google Chrome", "Notepad", "Power Bank review - YouTube", "Instagram",
     "River bank photos", "Paint", "Sacred Games", "WhatsApp", "Chaser", "", None],
)  # fmt: skip
def test_ordinary_names(name):
    assert not blocked_name(name)


@pytest.mark.parametrize(
    "url",
    ["https://netbanking.hdfcbank.com/x", "onlinesbi.sbi.co.in", "www.icicibank.com",
     "https://www.paypal.com/in", "paytm.com", "https://pay.google.com",
     "https://passwords.google.com", "https://kite.zerodha.com", "vault.bitwarden.com"],
)  # fmt: skip
def test_blocked_sites(url):
    assert blocked_url(url)


@pytest.mark.parametrize(
    "url",
    ["https://youtube.com/paypal", "github.com/bitwarden", "https://www.instagram.com",
     "https://otherwise.com", "https://databank.worldbank.org.example.dev", "", None],
)  # fmt: skip
def test_ordinary_sites(url):
    assert not blocked_url(url)


def test_the_pc_tools_refuse(monkeypatch):
    monkeypatch.setattr(pc_control, "open_path", lambda *_a: pytest.fail("opened"))
    monkeypatch.setattr(
        pc_control.webbrowser, "open", lambda *_a: pytest.fail("opened")
    )
    with pytest.raises(GuardedAppError):
        pc_control.run("open_app", {"name": "PhonePe"}, "open phonepe")
    with pytest.raises(GuardedAppError):
        pc_control.run("open_website", {"url_or_search": "paypal.com"}, "open paypal")
    with pytest.raises(GuardedAppError):
        pc_control.execute("open_url", {"url": "https://paypal.com"})


def test_a_redirect_to_a_bank_is_not_read(monkeypatch):
    page = SimpleNamespace(url="https://netbanking.hdfcbank.com/")
    worker = SimpleNamespace(call=lambda fn: fn(SimpleNamespace(_page=lambda: page)))
    monkeypatch.setattr(browser_control, "_w", lambda: worker)
    with pytest.raises(GuardedAppError):
        browser_control.execute("browser_click", {"text": "Login"})
