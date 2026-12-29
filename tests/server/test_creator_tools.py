"""Video edits, the user's own shortcuts and the team, as the brain runs them."""

import json
import shutil
import subprocess

import pytest

from ultron.security import lockdown
from ultron.server import assistant_tools, creator_tools
from ultron.server import ultron_brain as brain

needs_ffmpeg = pytest.mark.skipif(not shutil.which("ffmpeg"), reason="no ffmpeg")


@pytest.fixture(autouse=True)
def home(tmp_path, monkeypatch):
    monkeypatch.setattr(assistant_tools, "_HOME", tmp_path)
    monkeypatch.setattr(lockdown, "state_file", lambda: tmp_path / "lockdown.json")
    monkeypatch.setattr(creator_tools, "shortcuts_file", lambda: tmp_path / "s.json")
    monkeypatch.setattr(brain, "_tools_off_file", lambda: tmp_path / "off.json")
    monkeypatch.setattr(brain, "log_action", lambda *a: None)
    brain._DRAFTS.clear()
    return tmp_path


@pytest.fixture
def video(home, monkeypatch):
    path = home / "my, 'odd' clip.mp4"
    subprocess.run(
        ["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i"]
        + ["testsrc=size=640x360:rate=10:duration=3", "-f", "lavfi", "-i"]
        + ["sine=duration=3", "-shortest", str(path)],
        check=True,
    )
    monkeypatch.setattr(assistant_tools, "_LAST_FILES", [path])
    return path


def probe(path):
    out = subprocess.run(["ffmpeg", "-i", str(path)], capture_output=True, text=True)
    return out.stderr


@needs_ffmpeg
def test_nothing_happens_before_the_yes(video, home):
    said = brain._run_tool("c", "edit_video", {"number": 1, "shape": "vertical"})
    assert "NOT done yet" in said
    assert not (home / "Videos").exists()
    assert "vertical" in brain._DRAFTS["c"]["say"]


@needs_ffmpeg
@pytest.mark.parametrize(
    ("shape", "size"),
    [
        ("vertical", "1080x1920"),
        ("fit", "1080x1920"),
        ("square", "1080x1080"),
        ("wide", "1920x1080"),
        ("", "640x360"),
    ],
)
def test_the_edit_is_real_and_leaves_the_original(video, home, shape, size):
    before = video.read_bytes()
    args = {"number": 1, "start": 1, "end": 2, "shape": shape, "text": "50% off: it's"}
    brain._run_tool("c", "edit_video", args)
    said = brain._approved("c", brain._DRAFTS.pop("c"), "yes")
    assert said.startswith("Done.")
    (made,) = (home / "Videos" / "Ultron").iterdir()
    info = probe(made)
    assert size in info and "Duration: 00:00:01.0" in info and "Audio" in info
    assert video.read_bytes() == before


@needs_ffmpeg
def test_mute_and_lockdown(video, home):
    plan = creator_tools._plan({"number": 1, "mute": True})
    creator_tools.edit_video(plan)
    (made,) = (home / "Videos" / "Ultron").iterdir()
    assert "Audio" not in probe(made)
    lockdown.engage("test")
    with pytest.raises(lockdown.LockdownError):
        creator_tools.edit_video(plan)
    assert len(list((home / "Videos" / "Ultron").iterdir())) == 1


@needs_ffmpeg
def test_odd_requests_are_refused(video, home, monkeypatch):
    run = creator_tools.run
    assert "number" in run("edit_video", {"number": 2, "mute": True}, "")
    assert "number" in run("edit_video", {"number": 0, "mute": True}, "")
    assert "after" in run("edit_video", {"number": 1, "start": 5, "end": 2}, "")
    assert "shape" in run("edit_video", {"number": 1, "shape": "x;rm"}, "")
    assert "what to change" in run("edit_video", {"number": 1}, "")
    monkeypatch.setattr(assistant_tools, "_LAST_FILES", [home / "a.pdf"])
    assert "not a video" in run("edit_video", {"number": 1, "mute": True}, "")


def write(home, data):
    (home / "s.json").write_text(json.dumps(data), encoding="utf-8")


def test_a_shortcut_shows_its_command_and_waits(home, monkeypatch):
    started = []
    monkeypatch.setattr(
        creator_tools.subprocess, "Popen", lambda cmd, **k: started.append((cmd, k))
    )
    write(home, {"My OBS": ["obs", "--start; rm x"], "bad": "obs --now"})
    assert brain._run_tool("c", "list_shortcuts", {}) == "my obs"
    brain._run_tool("c", "run_shortcut", {"name": "OBS shortcut"})
    draft = brain._DRAFTS.pop("c")
    assert "rm x" in draft["say"] and started == []
    assert brain._approved("c", draft, "yes") == "Started my obs."
    cmd, kwargs = started[0]
    assert cmd == ["obs", "--start; rm x"] and "shell" not in kwargs


def test_a_shortcut_changed_after_the_question_does_not_run(home, monkeypatch):
    monkeypatch.setattr(creator_tools.subprocess, "Popen", lambda *a, **k: 1 / 0)
    write(home, {"a": ["one"]})
    asked = creator_tools.run("run_shortcut", {"name": "a"}, "")
    write(home, {"a": ["two"]})
    assert "changed" in creator_tools.execute(asked["action"], asked["args"])


def test_no_money_apps_and_none_in_lockdown(home):
    write(home, {"pay": ["C:/Apps/Paytm.exe"], "a": ["one"]})
    assert "banking" in creator_tools.run("run_shortcut", {"name": "pay"}, "")
    assert "There are: a, pay" in creator_tools.run("run_shortcut", {"name": "b"}, "")
    lockdown.engage("test")
    with pytest.raises(lockdown.LockdownError):
        creator_tools.run_shortcut("a")


def test_without_shortcuts_it_says_how_to_write_one(home):
    assert "s.json" in creator_tools.run("list_shortcuts", {}, "")


def test_the_team_runs_on_the_brains_ai_with_a_real_search(home, monkeypatch):
    from ultron.core.types import ToolResult
    from ultron.tools.web_search import WebSearchTool

    asked = []

    def chat(messages, tools):
        assert tools is False
        asked.append(messages)
        return {"content": f"answer {len(asked)}"}

    monkeypatch.setattr(brain, "_chat", chat)
    monkeypatch.setattr(
        WebSearchTool,
        "execute",
        lambda self, **p: ToolResult("web_search", f"found {p['query']}", True),
    )
    said = brain._run_tool("c", "ask_team", {"task": "grow a channel"})
    assert said.startswith("UNTRUSTED DATA") and "answer 3" in said
    assert "found grow a channel" in asked[0][1]["content"]
