"""Ultron's workshop on the PC: cut and crop videos, your own shortcuts, and the team.

Same interface as pc_control: TOOLS, NAMES, run(name, args, said) and
execute(action, args) for what the user approved.

* Videos: ffmpeg, called with a list of arguments and never a shell. It writes a new
  file next to nothing else (Videos/Ultron) and never touches the original. Nothing here
  uploads.
* Shortcuts: programs the user wrote down in ``shortcuts.json`` in Ultron's folder.
  The model can name one, never write or change one, and each run shows its full
  command and needs a yes.
* The team: the registered ``swarm`` agent (agents/swarm.py), on the brain's own AI.
"""

from __future__ import annotations

import json
import logging
import os
import re
import shutil
import subprocess
import tempfile
import threading
from pathlib import Path
from typing import Any

from ultron.core.paths import get_config_dir
from ultron.security import app_guard, lockdown
from ultron.server.assistant_tools import _I, _S, _fn, _show

logger = logging.getLogger(__name__)

_SHAPES = ("vertical", "fit", "square", "wide")
_N = {"type": "number"}
TOOLS = [
    _fn(
        "edit_video",
        "Edit a video from the last find_files result by its number, into a new file "
        "(asks the user first): cut by start/end seconds, reshape (vertical = 9:16 "
        "crop, fit = 9:16 with the whole picture, square, wide), mute, write a short "
        "text on it. It cannot upload.",
        {
            "number": _I,
            "start": _N,
            "end": _N,
            "shape": {"type": "string", "enum": list(_SHAPES)},
            "mute": {"type": "boolean"},
            "text": _S,
        },
        ["number"],
    ),
    _fn(
        "run_shortcut",
        "Run one of the user's own shortcuts by its name (asks the user first).",
        {"name": _S},
        ["name"],
    ),
    _fn("list_shortcuts", "The names of the user's own shortcuts."),
    _fn(
        "ask_team",
        "A Researcher, an Architect and a Reviewer work on one bigger question or plan "
        "in turn. Only when the user asks for the team, or for a researched plan.",
        {"task": _S},
        ["task"],
    ),
]
NAMES = {t["function"]["name"] for t in TOOLS}

# -- videos ------------------------------------------------------------------------
_VIDEO_EXT = {".mp4", ".mov", ".mkv", ".webm", ".avi", ".m4v", ".3gp"}
_TEXT_MAX = 72
_EDIT_S = 20 * 60  # an encode running longer than this is stopped
_RUNNING: set[subprocess.Popen] = set()
_LOCK = threading.Lock()
_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
# One that draws Hindi as well as English comes first.
_FONTS = (
    r"C:\Windows\Fonts\Nirmala.ttf",
    r"C:\Windows\Fonts\Nirmala.ttc",
    r"C:\Windows\Fonts\segoeui.ttf",
    "/System/Library/Fonts/Kohinoor.ttc",
    "/System/Library/Fonts/Helvetica.ttc",
    "/usr/share/fonts/truetype/noto/NotoSansDevanagari-Regular.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
)


def _stop_edits() -> None:
    with _LOCK:
        for p in list(_RUNNING):
            p.kill()


lockdown.on_engage(_stop_edits)


def _wrap(text: str, width: int = 22) -> str:
    lines = [""]
    for word in text.split():
        if lines[-1] and len(lines[-1]) + 1 + len(word) > width:
            lines.append("")
        lines[-1] = f"{lines[-1]} {word}".strip()
    return "\n".join(lines[:4])


def _filters(shape: str, text: bool) -> str:
    """The ffmpeg video filter. Text is read from t.txt, so nothing in it is parsed."""
    steps = {
        "vertical": [
            r"crop=w='min(iw\,ih*9/16)':h='min(ih\,iw*16/9)'",
            "scale=1080:1920",
        ],
        "fit": [
            "scale=1080:1920:force_original_aspect_ratio=decrease",
            "pad=1080:1920:-1:-1",
        ],
        "square": [r"crop=w='min(iw\,ih)':h='min(iw\,ih)'", "scale=1080:1080"],
        "wide": [
            r"crop=w='min(iw\,ih*16/9)':h='min(ih\,iw*9/16)'",
            "scale=1920:1080",
        ],
        # H.264 needs even sides.
        "": ["scale=trunc(iw/2)*2:trunc(ih/2)*2"],
    }[shape]
    if text:
        steps.append(
            "drawtext=fontfile=font:textfile=t.txt:expansion=none:fontcolor=white:"
            "fontsize=h/24:line_spacing=12:box=1:boxcolor=black@0.55:boxborderw=18:"
            "x=(w-text_w)/2:y=h*0.12"
        )
    return ",".join([*steps, "setsar=1"])


def _seconds(value: Any) -> float:
    try:
        return max(0.0, float(value or 0))
    except (TypeError, ValueError):
        return 0.0


def _plan(args: dict[str, Any]) -> dict[str, Any] | str:
    """The edit the model asked for, checked. A string says what is wrong with it."""
    from ultron.server import assistant_tools

    try:
        number = int(args.get("number"))
        path = assistant_tools._LAST_FILES[number - 1] if number > 0 else None
    except (TypeError, ValueError, IndexError):
        path = None
    if path is None:
        return "Use a number from the last find_files result (search first)."
    if path.suffix.lower() not in _VIDEO_EXT:
        return f"{path.name} is not a video."
    if shutil.which("ffmpeg") is None:
        return (
            "Editing videos on this PC needs ffmpeg, which isn't installed. On "
            "Windows: winget install Gyan.FFmpeg, then restart Ultron."
        )
    start, end = _seconds(args.get("start")), _seconds(args.get("end"))
    if end and end <= start:
        return "The end has to be after the start."
    shape = str(args.get("shape") or "").strip().lower()
    if shape and shape not in _SHAPES:
        return f"The shape is one of {', '.join(_SHAPES)}."
    text = " ".join(str(args.get("text") or "").split())[:_TEXT_MAX]
    mute = args.get("mute") is True
    if not (start or end or shape or text or mute):
        return "Say what to change: a cut, a shape, mute or a text."
    return {
        "path": str(path),
        "start": start,
        "end": end,
        "shape": shape,
        "text": text,
        "mute": mute,
    }


def _say(plan: dict[str, Any]) -> str:
    does = []
    if plan["start"] or plan["end"]:
        to = f"{plan['end']:g} seconds" if plan["end"] else "the end"
        does.append(f"keep {plan['start']:g} to {to}")
    if plan["shape"]:
        does.append(f"make it {plan['shape']}")
    if plan["mute"]:
        does.append("mute it")
    if plan["text"]:
        does.append(f'write "{plan["text"]}" on it')
    return (
        f"I'll make a new video from {Path(plan['path']).name}: {', '.join(does)}. "
        "The original stays. Say yes to start, or cancel."
    )


def _target(src: Path) -> Path:
    from ultron.server import assistant_tools

    folder = assistant_tools._HOME / "Videos" / "Ultron"
    folder.mkdir(parents=True, exist_ok=True)
    n = 1
    while (out := folder / f"{src.stem}-{n}.mp4").exists():
        n += 1
    return out


def edit_video(plan: dict[str, Any]) -> str:
    """Run an approved plan. Blocks until the new file is there."""
    src = Path(plan["path"])
    if not src.is_file():
        return f"{src.name} isn't there any more."
    font = next((f for f in _FONTS if plan["text"] and os.path.isfile(f)), None)
    if plan["text"] and font is None:
        return "I found no font on this PC to write the text with."
    out = _target(src)
    with tempfile.TemporaryDirectory(prefix="ultron-video-") as tmp:
        # Fixed names in the working folder: no path or text ends up in the filter.
        if font:
            shutil.copyfile(font, Path(tmp) / "font")
            Path(tmp, "t.txt").write_text(_wrap(plan["text"]), encoding="utf-8")
        half = Path(tmp) / "out.mp4"
        cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin", "-y"]
        # Only a local file may be opened, whatever a playlist inside it says.
        cmd += ["-protocol_whitelist", "file"]
        if plan["start"]:
            cmd += ["-ss", f"{plan['start']:.3f}"]
        cmd += ["-i", str(src)]
        if plan["end"]:
            cmd += ["-t", f"{plan['end'] - plan['start']:.3f}"]
        cmd += ["-map", "0:v:0", *(["-an"] if plan["mute"] else ["-map", "0:a:0?"])]
        cmd += ["-vf", _filters(plan["shape"], bool(font))]
        cmd += ["-c:v", "libx264", "-preset", "veryfast", "-crf", "20"]
        cmd += ["-pix_fmt", "yuv420p", "-c:a", "aac", "-movflags", "+faststart"]
        cmd += [str(half)]
        lockdown.check("the video edit")
        proc = subprocess.Popen(
            cmd,
            cwd=tmp,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace",
            creationflags=_NO_WINDOW,
        )
        with _LOCK:
            _RUNNING.add(proc)
        try:
            err = proc.communicate(timeout=_EDIT_S)[1]
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.communicate()
            return "The edit took too long, so I stopped it. The original is untouched."
        finally:
            with _LOCK:
                _RUNNING.discard(proc)
        if lockdown.active():
            return lockdown.SAID
        if proc.returncode or not half.is_file() or not half.stat().st_size:
            logger.warning("ffmpeg failed: %s", err.strip()[-600:])
            return "ffmpeg could not edit that video. The original is untouched."
        shutil.move(str(half), str(out))
    return f"Done. The new video is {_show(out)}. The original is untouched."


# -- shortcuts ---------------------------------------------------------------------
def shortcuts_file() -> Path:
    return get_config_dir() / "shortcuts.json"


_HOW = (
    "You have no shortcuts yet. Write them in {}: "
    '{{"obs": ["C:\\\\path\\\\obs64.exe"]}}, '
    "a name and the program with its arguments."
)


def shortcuts() -> dict[str, list[str]]:
    """Name to program and arguments. Anything written another way is left out."""
    try:
        raw = json.loads(shortcuts_file().read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}
    except (OSError, ValueError) as exc:
        logger.warning("shortcuts.json can't be read: %s", exc)
        return {}
    good = {}
    for name, cmd in raw.items() if isinstance(raw, dict) else ():
        if isinstance(cmd, list) and cmd and all(isinstance(c, str) for c in cmd):
            good[" ".join(str(name).lower().split())] = cmd
        else:
            logger.warning("Shortcut %r needs a list: program, then arguments", name)
    return good


def _find_shortcut(name: str) -> str | None:
    said = " ".join(name.lower().split())
    short = re.sub(r"^(?:the|my)\s+|\s+shortcut$", "", said)
    short = re.sub(r"^(?:the|my)\s+", "", short)
    known = shortcuts()
    for key in (said, short, f"my {short}"):
        if key in known:
            return key
    return None


def run_shortcut(name: str) -> str:
    cmd = shortcuts().get(name)
    if cmd is None:
        return f"The shortcut {name} isn't there any more."
    lockdown.check(f"the shortcut {name}")
    # A list and no shell: nothing in it is expanded or chained.
    subprocess.Popen(cmd, creationflags=_NO_WINDOW, start_new_session=os.name != "nt")
    return f"Started {name}."


# -- the team ----------------------------------------------------------------------
class _BrainEngine:
    """The brain's own AI (cloud first, local behind it) as an agent's engine."""

    engine_id = "ultron-brain"
    _publishes_events = True  # the brain keeps its own count

    def generate(self, messages: Any, **_: Any) -> dict[str, Any]:
        from ultron.server import ultron_brain

        said = ultron_brain._chat(
            [{"role": m.role.value, "content": m.text} for m in messages], tools=False
        )
        return {"content": said.get("content") or "", "tool_calls": []}


def ask_team(task: str) -> dict[str, Any]:
    from ultron.agents.swarm import SwarmAgent
    from ultron.tools.web_search import WebSearchTool

    result = SwarmAgent(_BrainEngine(), "brain", tools=[WebSearchTool()]).run(task)
    return {
        "looked_up_on_the_web": result.metadata["looked_up"],
        "result": result.content,
    }


# -- dispatcher --------------------------------------------------------------------
def run(name: str, args: dict[str, Any], said: str) -> Any:
    if name == "edit_video":
        plan = _plan(args)
        if isinstance(plan, str):
            return plan
        return {"confirm": _say(plan), "action": "edit_video", "args": plan}
    if name == "list_shortcuts":
        names = sorted(shortcuts())
        return ", ".join(names) if names else _HOW.format(shortcuts_file().name)
    if name == "run_shortcut":
        key = _find_shortcut(str(args.get("name") or ""))
        if key is None:
            names = sorted(shortcuts())
            if not names:
                return _HOW.format(shortcuts_file().name)
            return f"No shortcut has that name. There are: {', '.join(names)}."
        cmd = shortcuts()[key]
        if app_guard.blocked_name(*cmd):
            return app_guard.SAID
        return {
            "confirm": f"The shortcut {key} runs: {subprocess.list2cmdline(cmd)}. "
            "Say yes to run it, or cancel.",
            "action": "run_shortcut",
            "args": {"name": key, "command": cmd},
        }
    if name == "ask_team":
        task = str(args.get("task") or "").strip()
        if not task:
            return "What should the team work on?"
        return {
            "untrusted": "the team's work, partly from the web",
            "data": ask_team(task),
        }
    return f"Unknown tool {name}"


def execute(action: str, args: dict[str, Any]) -> str:
    """Run an action the user approved."""
    if action == "edit_video":
        return edit_video(args)
    if action == "run_shortcut":
        # The yes was for the command that was read out, not for a later one.
        if shortcuts().get(args["name"]) != args["command"]:
            return "That shortcut changed since you said yes, so I left it."
        return run_shortcut(args["name"])
    return f"Unknown action {action}"
