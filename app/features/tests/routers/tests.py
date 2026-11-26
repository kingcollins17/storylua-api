"""System testing and diagnostic endpoints.

Add or remove router functions here as needed when testing different parts of the system.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy import text

from app.core.deps import Actor, SessionDep, get_current_actor

router = APIRouter(prefix="/tests", tags=["tests"])


@router.get("/ping", summary="Basic test ping")
async def test_ping() -> dict[str, str]:
    """Verify the test router is reachable."""
    return {"status": "ok", "feature": "tests"}


@router.get("/db", summary="Verify database connectivity")
async def test_db_connection(session: SessionDep) -> dict[str, str]:
    """Execute a lightweight query to verify PostgreSQL connectivity."""
    await session.exec(text("SELECT 1"))  # type: ignore[call-overload]
    return {"status": "ok", "database": "connected"}


@router.get("/whoami", summary="Inspect resolved request actor")
async def test_whoami(
    actor: Annotated[Actor, Depends(get_current_actor)],
) -> dict[str, object]:
    """Return the resolved actor (user, guest, or anonymous) for the current token."""
    return {
        "is_authenticated": actor.is_authenticated,
        "is_guest": actor.is_guest,
        "owner_id": str(actor.owner_id) if actor.owner_id else None,
        "email": actor.user.email if actor.user else None,
    }

