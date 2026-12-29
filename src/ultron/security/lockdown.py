"""Global Lockdown: one switch that stops every action Ultron can take.

The state is a small file in the config folder, so it holds across processes (the
server, the CLI, the desktop app) and across restarts. Code that acts asks
:func:`active` (or :func:`check`) right before it acts, so there is no route left
that an earlier approval could still slip through.

* Anyone who can reach Ultron may *engage* it: stopping is always safe.
* Only a person at this PC may *release* it. No tool, model or phone can.
* A state file that cannot be read counts as locked. Failing open would turn a
  damaged disk into permission to act.
"""

from __future__ import annotations

import json
import logging
import os
import threading
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

from ultron.core.paths import get_config_dir

logger = logging.getLogger(__name__)

SAID = (
    "Lockdown is on. I'm not touching anything until you release it on this PC: "
    "press Release in the red bar, or run `ultron lockdown off`."
)

_LOCK = threading.RLock()
_LISTENERS: list[Callable[[], None]] = []


class LockdownError(RuntimeError):
    """An action was refused because Lockdown is on."""

    def __init__(self, what: str = "") -> None:
        super().__init__(f"{SAID} (Refused: {what})" if what else SAID)


def state_file() -> Path:
    return get_config_dir() / "lockdown.json"


def state() -> dict[str, Any]:
    """``{"on": bool, "by": str, "at": float}``; unreadable means on."""
    try:
        raw = state_file().read_text(encoding="utf-8")
    except FileNotFoundError:
        return {"on": False, "by": "", "at": 0.0}
    except OSError:
        logger.error("Lockdown state cannot be read; treating it as on")
        return {"on": True, "by": "unreadable state file", "at": 0.0}
    try:
        data = json.loads(raw)
        on = data["on"]
        if not isinstance(on, bool):
            raise TypeError("on must be true or false")
        return {"on": on, "by": str(data.get("by", "")), "at": float(data.get("at", 0))}
    except (ValueError, KeyError, TypeError, AttributeError):
        logger.error("Lockdown state is damaged; treating it as on")
        return {"on": True, "by": "damaged state file", "at": 0.0}


def active() -> bool:
    return bool(state()["on"])


def check(what: str = "") -> None:
    """Raise :class:`LockdownError` when Lockdown is on."""
    if active():
        raise LockdownError(what)


def _write(data: dict[str, Any]) -> None:
    path = state_file()
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f"{path.name}.{os.getpid()}.{threading.get_ident()}.tmp")
    tmp.write_text(json.dumps(data), encoding="utf-8")
    os.replace(tmp, path)


def on_engage(fn: Callable[[], None]) -> None:
    """Run *fn* the moment this process engages Lockdown (drop drafts, stop Pilot)."""
    with _LOCK:
        if fn not in _LISTENERS:
            _LISTENERS.append(fn)


def engage(by: str = "user") -> dict[str, Any]:
    """Stop everything. Safe to call twice; the first caller and time are kept."""
    with _LOCK:
        now = state()
        if not (now["on"] and now["at"]):
            now = {"on": True, "by": by[:60], "at": time.time()}
            _write(now)
            logger.warning("Lockdown engaged by %s", now["by"])
        listeners = list(_LISTENERS)
    for fn in listeners:
        try:
            fn()
        except Exception:  # noqa: BLE001 - one broken listener must not keep others running
            logger.exception("Lockdown listener failed")
    return now


def release(by: str = "user") -> dict[str, Any]:
    """Allow actions again. Callers must make sure a person at this PC asked."""
    with _LOCK:
        now = {"on": False, "by": by[:60], "at": time.time()}
        _write(now)
        logger.warning("Lockdown released by %s", now["by"])
        return now


__all__ = [
    "LockdownError",
    "SAID",
    "active",
    "check",
    "engage",
    "on_engage",
    "release",
    "state",
    "state_file",
]
