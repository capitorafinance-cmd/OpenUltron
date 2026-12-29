"""Lockdown stops every route, survives damage, and only a person here releases it."""

from __future__ import annotations

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from ultron.core.types import ToolCall, ToolResult
from ultron.security import lockdown
from ultron.server import ultron_brain as brain
from ultron.server.lockdown_middleware import allowed, lockdown_middleware
from ultron.tools._stubs import BaseTool, ToolExecutor, ToolSpec
from ultron.tools.approval_store import ApprovalStore

LOCAL = "http://127.0.0.1:8000"


@pytest.fixture(autouse=True)
def own_state(tmp_path, monkeypatch):
    monkeypatch.setattr(lockdown, "state_file", lambda: tmp_path / "lockdown.json")
    brain._DRAFTS.clear()
    yield
    brain._DRAFTS.clear()


class _Tool(BaseTool):
    tool_id = "t"

    def __init__(self, name="t", confirm=False, during=None):
        self._name, self._confirm, self._during = name, confirm, during
        self.ran = 0

    @property
    def spec(self):
        return ToolSpec(
            name=self._name, description="", requires_confirmation=self._confirm
        )

    def execute(self, **_params):
        self.ran += 1
        return ToolResult(tool_name=self._name, content="ran")


@pytest.fixture
def client():
    app = FastAPI()
    app.include_router(brain.ultron_router)

    @app.post("/v1/agents/start")
    def start():
        return {"started": True}

    app.add_middleware(lockdown_middleware)
    return TestClient(app, base_url=LOCAL)


def test_off_by_default_then_on_then_off():
    assert not lockdown.active()
    lockdown.engage("test")
    assert lockdown.active() and lockdown.state()["by"] == "test"
    lockdown.release()
    assert not lockdown.active()


@pytest.mark.parametrize("text", ["", "{", "[]", '{"on": "no"}', "null"])
def test_a_damaged_file_means_locked(text):
    lockdown.state_file().write_text(text)
    assert lockdown.active()
    lockdown.engage("me")  # a real engage replaces the damaged one
    assert lockdown.state()["by"] == "me"


def test_engaging_twice_keeps_the_first():
    first = lockdown.engage("a")
    assert lockdown.engage("b") == first


def test_no_tool_runs_even_with_a_yes():
    tool = _Tool(confirm=True)
    ex = ToolExecutor([tool], interactive=True, confirm_callback=lambda _p: True)
    call = ToolCall(id="1", name="t", arguments="{}")
    assert ex.execute(call).success
    lockdown.engage()
    result = ex.execute(call)
    assert not result.success and "Lockdown" in result.content
    assert tool.ran == 1


def test_engaged_while_the_question_is_open_beats_the_yes():
    tool = _Tool(confirm=True)

    def yes(_prompt):
        lockdown.engage()
        return True

    ex = ToolExecutor([tool], interactive=True, confirm_callback=yes)
    assert not ex.execute(ToolCall(id="1", name="t", arguments="{}")).success
    assert tool.ran == 0


def test_the_brain_refuses_tools_and_forgets_what_waits_for_a_yes(monkeypatch):
    monkeypatch.setattr(brain, "_run_tool_raw", lambda *a: pytest.fail("ran"))
    monkeypatch.setattr(brain, "send_email", lambda *a: pytest.fail("sent"))
    draft = {"ts": 9e9, "to": "a@b.co", "subject": "", "body": ""}
    brain._DRAFTS["c"] = dict(draft)
    lockdown.engage()
    assert brain._DRAFTS == {}
    assert brain._run_tool("c", "open_app", {"name": "x"}) == lockdown.SAID
    assert brain._approved("c", draft, "yes") == lockdown.SAID


@pytest.mark.parametrize(
    "said",
    ["lockdown", "Ultron, lockdown!", "Emergency stop.", "stop everything",
     "sab band karo", "ultron sab kuch rok do", "सब बंद करो", "engage lockdown mode"],
)  # fmt: skip
def test_words_engage_it(said):
    out = list(brain.reply_stream("c", [{"role": "user", "content": said}]))
    assert lockdown.active() and "Lockdown" in out[0]


@pytest.mark.parametrize(
    "said", ["stop", "when did the covid lockdown start", "write about lockdown"]
)
def test_talk_about_it_does_not(said):
    assert not brain._LOCK_WORDS.fullmatch(said)


@pytest.mark.parametrize(
    "said", ["release the lockdown", "lockdown off", "lockdown hata do"]
)
def test_words_never_release_it(said):
    lockdown.engage()
    out = list(brain.reply_stream("c", [{"role": "user", "content": said}]))
    assert lockdown.active() and "Release" in out[0]


def test_routes(client):
    url = "/v1/ultron/lockdown"
    assert client.get(url).json()["on"] is False
    assert client.post("/v1/agents/start").status_code == 200
    assert client.post(url).json()["on"] is True
    assert client.post("/v1/agents/start").status_code == 423
    assert client.delete(url).json()["on"] is False
    assert client.post("/v1/agents/start").status_code == 200


def test_a_phone_may_engage_but_not_release(client, monkeypatch):
    from ultron import phone_link

    monkeypatch.setattr(phone_link, "is_local", lambda headers: False)
    monkeypatch.setattr(phone_link, "verify", lambda key: key == "k")
    url, key = "/v1/ultron/lockdown", {phone_link.HEADER: "k"}
    assert client.post(url).status_code == 403
    assert client.post(url, headers=key).json()["by"] == "phone"
    assert client.delete(url, headers=key).status_code == 403
    assert lockdown.active()


def test_only_reads_talk_and_a_no_pass():
    assert allowed("GET", "/v1/agents") and allowed("POST", "/v1/ultron/reply/stream")
    assert allowed("POST", "/v1/approvals/x/deny")
    for path in ("/v1/approvals/x/approve", "/v1/tools/run", "/webhooks/telegram"):
        assert not allowed("POST", path)
    assert not allowed("DELETE", "/v1/agents/x")


def test_the_whole_server_has_it():
    import inspect

    from ultron.server import app

    source = inspect.getsource(app.create_app)
    assert "add_middleware(lockdown_middleware)" in source


def test_an_approval_given_before_no_longer_counts(tmp_path, monkeypatch):
    from ultron.server import approval_routes

    store = ApprovalStore(str(tmp_path / "a.db"))
    monkeypatch.setattr(approval_routes, "_store", store)
    a = store.queue_action("x", "x", {}, "k", "high")
    b = store.queue_action("x", "x", {}, "k", "high")
    assert store.decide(a.id, True)
    lockdown.engage()
    assert store.list_approved() == [] and store.list_pending() == []
    assert not store.decide(b.id, True)


def test_no_channel_sends(monkeypatch):
    from ultron.channels._stubs import BaseChannel, ChannelStatus

    sent = []

    class Fake(BaseChannel):
        def connect(self): ...
        def disconnect(self): ...
        def status(self):
            return ChannelStatus.CONNECTED

        def list_channels(self):
            return []

        def on_message(self, handler): ...
        def send(self, channel, content, *, conversation_id="", metadata=None):
            sent.append(content)
            return True

    ch = Fake()
    assert ch.send("me", "one")
    lockdown.engage()
    assert ch.send("me", "two") is False
    assert sent == ["one"]
