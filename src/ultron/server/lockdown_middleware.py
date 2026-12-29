"""While Lockdown is on, refuse every request that could change or start something.

The second line of defence: the tools check Lockdown themselves. This also covers
routes that act without a tool (start an agent, send on a channel, install a
skill) and any route added later, because it lists what stays allowed.
"""

from __future__ import annotations

from typing import Any

from ultron.security import lockdown

_READS = {"GET", "HEAD", "OPTIONS"}
# Talking, listening and stopping still work. The brain refuses its tools itself.
_TALK = (
    "/v1/ultron/lockdown",
    "/v1/ultron/reply",
    "/v1/ultron/speak",
    "/v1/ultron/voice",
    "/v1/ultron/history",
    "/v1/ultron/presence",
    "/v1/ultron/accessibility",
    "/v1/speech/",
)
_TALK_EXACT = {"/v1/chat/completions"}


def allowed(method: str, path: str) -> bool:
    return (
        method in _READS
        or path in _TALK_EXACT
        or path.startswith(_TALK)
        or (path.startswith("/v1/approvals/") and path.endswith("/deny"))
    )


def lockdown_middleware(app: Any) -> Any:
    async def guarded(scope: Any, receive: Any, send: Any) -> None:
        if (
            scope["type"] == "http"
            and not allowed(scope["method"], scope["path"])
            and lockdown.active()
        ):
            from starlette.responses import JSONResponse

            await JSONResponse({"detail": lockdown.SAID}, status_code=423)(
                scope, receive, send
            )
            return
        await app(scope, receive, send)

    return guarded


__all__ = ["allowed", "lockdown_middleware"]
