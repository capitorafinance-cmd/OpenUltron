"""Ask the person at the HUD before a tool runs, and wait for the answer.

The server's agents used to pass ``lambda _prompt: True``, which approved every
tool that asks. This puts the question in the approval queue that the HUD's bell
shows, and runs the tool only after Approve. No answer in time means no.
"""

from __future__ import annotations

import logging
import time
from collections.abc import Callable

from ultron.security import lockdown

logger = logging.getLogger(__name__)

WAIT_S = 120.0
POLL_S = 0.4


def ask_and_wait(
    prompt: str,
    *,
    agent_id: str = "",
    store: object | None = None,
    wait_s: float = WAIT_S,
) -> bool:
    """Queue *prompt* for the user. True only for a yes to this very question."""
    from ultron.server.ultron_safety import redact
    from ultron.tools.approval_store import (
        STATUS_APPROVED,
        STATUS_EXECUTED,
        STATUS_PENDING,
        TIER_HIGH,
        ApprovalStore,
    )

    if lockdown.active():
        return False
    own = store is None
    db = ApprovalStore() if own else store
    try:
        action = db.queue_action(
            action_type="tool_confirm",
            description=redact(prompt)[:600],
            payload={"agent": agent_id},
            permission_key=f"tool_confirm:{agent_id}",
            tier=TIER_HIGH,
            ttl_seconds=wait_s,
        )
        end = time.monotonic() + wait_s
        while time.monotonic() < end and not lockdown.active():
            now = db.get_action(action.id)
            if now is None or now.status not in (STATUS_PENDING, STATUS_APPROVED):
                return False
            if now.status == STATUS_APPROVED:
                # Used up in the same step, so one yes can never run two things.
                return (
                    db.move(action.id, STATUS_APPROVED, STATUS_EXECUTED)
                    and not lockdown.active()
                )
            time.sleep(POLL_S)
        db.expire(action.id)
        return False
    except Exception:
        logger.exception("Approval question failed; treating it as a no")
        return False
    finally:
        if own:
            db.close()


def confirm_with_user(agent_id: str = "") -> Callable[[str], bool]:
    """A ``confirm_callback`` for ToolExecutor that asks in the HUD."""
    return lambda prompt: ask_and_wait(prompt, agent_id=agent_id)


__all__ = ["ask_and_wait", "confirm_with_user"]
