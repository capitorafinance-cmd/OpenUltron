"""Green runs, yellow and red ask, local code is off, and a model can't decide that."""

from __future__ import annotations

import threading
import time

import pytest

from tests.security.test_lockdown import _Tool
from ultron.core.types import ToolCall
from ultron.security import approvals, lockdown, tiers
from ultron.security.tiers import Tier, action_tier, tool_tier
from ultron.tools._stubs import ToolExecutor
from ultron.tools.approval_store import ApprovalStore


@pytest.fixture(autouse=True)
def own_state(tmp_path, monkeypatch):
    monkeypatch.setattr(lockdown, "state_file", lambda: tmp_path / "lockdown.json")
    monkeypatch.delenv("ULTRON_ALLOW_LOCAL_CODE", raising=False)


@pytest.mark.parametrize(
    "name, args, tier",
    [
        ("file_read", {}, Tier.GREEN),
        ("web_search", {}, Tier.GREEN),
        ("http_request", {"method": "get"}, Tier.GREEN),
        ("http_request", {"method": "POST"}, Tier.RED),
        ("file_write", {}, Tier.YELLOW),
        ("channel_send", {}, Tier.RED),
        ("docker_shell_exec", {}, Tier.RED),
        ("record_decision", {"approved": True}, Tier.RED),
        ("record_decision", {"approved": False}, Tier.GREEN),
    ],
)
def test_tiers(name, args, tier):
    assert tool_tier(_Tool(name), args) is tier


def test_an_outside_mcp_tool_asks():
    tool = _Tool("anything")
    tool.tool_id = "mcp_adapter"
    assert tool_tier(tool) is Tier.YELLOW


def _run(name, **kwargs):
    tool = _Tool(name)
    ex = ToolExecutor([tool], **kwargs)
    return tool, ex.execute(ToolCall(id="1", name=name, arguments="{}"))


def test_yellow_and_red_without_anyone_to_ask_do_not_run():
    for name in ("file_write", "channel_send"):
        tool, result = _run(name)
        assert not result.success and tool.ran == 0
    assert _run("file_read")[1].success


@pytest.mark.parametrize("name", sorted(tiers.LOCAL_CODE))
def test_local_code_is_off_even_with_a_yes(name, monkeypatch):
    yes = {"interactive": True, "confirm_callback": lambda _p: True}
    tool, result = _run(name, **yes)
    assert tool.ran == 0 and "allow_local_code" in result.content
    monkeypatch.setenv("ULTRON_ALLOW_LOCAL_CODE", "1")
    assert _run(name, **yes)[1].success


def test_a_model_cannot_call_a_deletion_trivial():
    assert action_tier("email_delete", "trivial") == "high"
    assert action_tier("something_new", "trivial") == "medium"
    assert action_tier("email_archive", "medium") == "medium"
    assert action_tier("email_archive", "nonsense") == "high"


@pytest.fixture
def store(tmp_path):
    s = ApprovalStore(str(tmp_path / "a.db"))
    yield s
    s.close()


def _answer(store, answer):
    def later():
        for _ in range(100):
            if waiting := store.list_pending():
                answer(waiting[0].id)
                return
            time.sleep(0.02)

    threading.Thread(target=later, daemon=True).start()


def test_a_yes_in_the_hud_runs_it_once(store, monkeypatch):
    monkeypatch.setattr(approvals, "POLL_S", 0.02)
    _answer(store, lambda i: store.decide(i, True))
    assert approvals.ask_and_wait("send it?", store=store, wait_s=5)
    assert store.list_approved() == []


def test_a_no_silence_or_lockdown_does_not(store, monkeypatch):
    monkeypatch.setattr(approvals, "POLL_S", 0.02)
    _answer(store, lambda i: store.decide(i, False))
    assert not approvals.ask_and_wait("a", store=store, wait_s=5)
    assert not approvals.ask_and_wait("b", store=store, wait_s=0.1)
    assert store.list_pending() == []
    _answer(store, lambda i: lockdown.engage())
    assert not approvals.ask_and_wait("c", store=store, wait_s=5)


def test_the_question_hides_secrets(store, monkeypatch):
    monkeypatch.setattr(approvals, "POLL_S", 0.02)
    seen = []
    _answer(store, lambda i: seen.append(store.get_action(i)) or store.decide(i, False))
    approvals.ask_and_wait("send ABCPL1234C", store=store, wait_s=5)
    assert "ABCPL1234C" not in seen[0].description


def test_a_denied_or_expired_question_cannot_be_approved(store):
    a = store.queue_action("x", "x", {}, "k", "high")
    assert store.decide(a.id, False) and not store.decide(a.id, True)
    b = store.queue_action("x", "x", {}, "k", "high", ttl_seconds=-1)
    assert not store.decide(b.id, True)
