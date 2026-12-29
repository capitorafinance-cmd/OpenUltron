"""REST endpoints for the proactive-agent approval queue."""

from __future__ import annotations

import logging
from typing import Any, Dict, Optional

from ultron.security import lockdown
from ultron.tools.approval_store import (
    ApprovalStore,
    PendingAction,
)

try:
    from fastapi import APIRouter, HTTPException
except ImportError:
    raise ImportError("fastapi is required for approval routes")

logger = logging.getLogger(__name__)

router = APIRouter()

# Singleton that shares the same DB file as ProactiveAgent (WAL mode is safe)
_store: Optional[ApprovalStore] = None


def _get_store() -> ApprovalStore:
    global _store
    if _store is None:
        _store = ApprovalStore()
    return _store


def _serialize(action: PendingAction) -> Dict[str, Any]:
    return {
        "id": action.id,
        "action_type": action.action_type,
        "description": action.description,
        "payload": action.payload,
        "permission_key": action.permission_key,
        "tier": action.tier,
        "status": action.status,
        "created_at": action.created_at,
        "expires_at": action.expires_at,
    }


@router.get("/v1/approvals/pending")
async def list_pending_approvals() -> Dict[str, Any]:
    store = _get_store()
    store.expire_stale()
    actions = store.list_pending()
    return {"actions": [_serialize(a) for a in actions], "count": len(actions)}


def _decide(action_id: str, approved: bool) -> None:
    store = _get_store()
    if store.get_action(action_id) is None:
        raise HTTPException(status_code=404, detail="Action not found")
    if not store.decide(action_id, approved):
        store.expire_stale()
        now = store.get_action(action_id)
        raise HTTPException(
            status_code=409,
            detail=f"This was already {now.status if now else 'removed'}.",
        )


@router.post("/v1/approvals/{action_id}/approve")
async def approve_action(action_id: str) -> Dict[str, Any]:
    if lockdown.active():
        raise HTTPException(status_code=423, detail=lockdown.SAID)
    _decide(action_id, True)
    logger.info("Action %s approved via UI", action_id)
    return {"status": "approved", "id": action_id}


@router.post("/v1/approvals/{action_id}/deny")
async def deny_action(action_id: str) -> Dict[str, Any]:
    _decide(action_id, False)
    logger.info("Action %s denied via UI", action_id)
    return {"status": "denied", "id": action_id}


def _revoke_on_lockdown() -> None:
    _get_store().revoke_all()


lockdown.on_engage(_revoke_on_lockdown)


__all__ = ["router"]
