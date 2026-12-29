"""The three approval tiers, decided in code and never by a model.

* GREEN: read-only or computed in memory. Runs without asking.
* YELLOW: changes something on this PC. Needs a yes.
* RED: leaves the PC, deletes, sends, or runs code. Needs a yes for that exact
  action, every time. A remembered or blanket approval does not count.

A tool that is not listed keeps its own ``requires_confirmation`` flag. An
unlisted tool of an external MCP server is YELLOW: nobody here knows what it does.
"""

from __future__ import annotations

import os
from enum import Enum
from typing import Any


class Tier(str, Enum):
    GREEN = "green"
    YELLOW = "yellow"
    RED = "red"


# Runs code or commands on this PC with the user's own rights. A filter over the
# source text is not a sandbox, so these are off unless the user opts in; the
# Docker tools below do the same work in a container.
LOCAL_CODE = frozenset({"shell_exec", "code_interpreter", "repl", "rlm_repl"})

_RED = LOCAL_CODE | {
    "code_interpreter_docker",
    "docker_shell_exec",
    "channel_send",
    "git_commit",
    "git_push",
    "record_decision",  # approving on the user's behalf is the user's to do
    "agent_kill",
}
_YELLOW = {
    "apply_patch",
    "browser_click",
    "browser_type",
    "file_write",
    "skill_manage",
}
_READ_METHODS = {"GET", "HEAD", "OPTIONS", ""}


def tool_tier(tool: Any, args: dict[str, Any] | None = None) -> Tier:
    """The tier of one call: *tool* is a BaseTool, *args* its parsed arguments."""
    args = args or {}
    name = tool.spec.name
    if name in _RED:
        if name == "record_decision" and not args.get("approved"):
            return Tier.GREEN  # saying no is always allowed
        return Tier.RED
    if name == "http_request":
        read = str(args.get("method") or "").upper() in _READ_METHODS
        return Tier.GREEN if read else Tier.RED
    if name in _YELLOW:
        return Tier.YELLOW
    if tool.spec.requires_confirmation:
        return Tier.RED
    if getattr(tool, "tool_id", "") == "mcp_adapter" and not getattr(
        tool, "read_only", False
    ):
        return Tier.YELLOW
    return Tier.GREEN


# Queued actions of the proactive agent. The model proposes a tier with each one,
# so it could call a deletion "trivial" and have it run unasked: this is the floor.
_ACTION_ORDER = ("trivial", "low", "medium", "high")
_ACTION_FLOOR = {
    "email_archive": "low",
    "sms_draft_reply": "low",
    "calendar_accept": "medium",
    "calendar_decline": "medium",
    "email_delete": "high",
    "sms_send": "high",
    "email_send": "high",
}


def action_tier(action_type: str, proposed: str) -> str:
    """The stricter of the model's tier and the floor for this kind of action."""
    floor = _ACTION_FLOOR.get(action_type, "medium")
    if proposed not in _ACTION_ORDER:
        proposed = "high"
    return max(floor, proposed, key=_ACTION_ORDER.index)


def local_code_allowed() -> bool:
    """Whether the user opted in to running code on this PC without a container."""
    env = os.environ.get("ULTRON_ALLOW_LOCAL_CODE")
    if env is not None:
        return env.strip().lower() in {"1", "true", "yes", "on"}
    try:
        from ultron.core.config import load_config

        return bool(load_config().security.allow_local_code)
    except Exception:  # noqa: BLE001 - an unreadable config never grants this
        return False


LOCAL_CODE_OFF = (
    "Running code directly on this PC is off. Use code_interpreter_docker or "
    "docker_shell_exec (they run in a container), or, if you accept the risk, set "
    "allow_local_code = true under [security] in the config."
)

__all__ = [
    "LOCAL_CODE",
    "LOCAL_CODE_OFF",
    "Tier",
    "action_tier",
    "local_code_allowed",
    "tool_tier",
]
