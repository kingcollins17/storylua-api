"""Authentication and actor identity dependencies."""

from typing import Annotated
from uuid import UUID

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer, OAuth2PasswordBearer
from pydantic import BaseModel
from sqlmodel.ext.asyncio.session import AsyncSession

from app.core.config import get_settings
from app.core.database import get_session
from app.core.models.user import User
from app.core.security import decode_access_token

settings = get_settings()
oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl=f"{settings.api_v1_prefix}/auth/login",
    auto_error=False,
)
oauth2_scheme_optional = OAuth2PasswordBearer(
    tokenUrl=f"{settings.api_v1_prefix}/auth/login",
    auto_error=False,
)
bearer_scheme = HTTPBearer(auto_error=False)

CREDENTIALS_EXCEPTION = HTTPException(
    status_code=status.HTTP_401_UNAUTHORIZED,
    detail="Could not validate credentials",
    headers={"WWW-Authenticate": "Bearer"},
)


class Actor(BaseModel):
    """Resolved request identity representing a signed-in user, a guest, or anonymous."""

    user: User | None = None
    guest_id: UUID | None = None

    @property
    def is_authenticated(self) -> bool:
        """Return True when the actor is a signed-in user."""
        return self.user is not None

    @property
    def is_guest(self) -> bool:
        """Return True when the actor is an identified guest."""
        return self.user is None and self.guest_id is not None

    @property
    def owner_id(self) -> UUID | None:
        """Return the user ID if authenticated, otherwise the guest ID."""
        if self.user is not None:
            return self.user.id
        return self.guest_id


async def _resolve_actor_from_token(token: str, session: AsyncSession) -> Actor:
    """Decode a Bearer token into an Actor, raising 401 on invalid or inactive tokens."""
    try:
        payload = decode_access_token(token)
        subject = payload.get("sub")
        token_type = payload.get("token_type", "access")
        if subject is None:
            raise CREDENTIALS_EXCEPTION
        subject_id = UUID(subject)
    except (jwt.PyJWTError, ValueError) as exc:
        raise CREDENTIALS_EXCEPTION from exc

    if token_type == "guest":
        return Actor(guest_id=subject_id)

    if token_type == "access":
        user = await session.get(User, subject_id)
        if user is None:
            raise CREDENTIALS_EXCEPTION
        return Actor(user=user)

    raise CREDENTIALS_EXCEPTION


async def _extract_token(
    oauth_token: Annotated[str | None, Depends(oauth2_scheme_optional)],
    bearer_creds: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
) -> str | None:
    """Extract Bearer token from either HTTPBearer or OAuth2PasswordBearer."""
    if bearer_creds is not None and bearer_creds.credentials:
        return bearer_creds.credentials
    return oauth_token


async def get_current_user(
    token: Annotated[str | None, Depends(_extract_token)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> User:
    """Require an authenticated user (rejects guest tokens)."""
    if token is None:
        raise CREDENTIALS_EXCEPTION
    actor = await _resolve_actor_from_token(token, session)
    if actor.user is None:
        raise CREDENTIALS_EXCEPTION
    return actor.user


async def get_current_actor(
    token: Annotated[str | None, Depends(_extract_token)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> Actor:
    """Resolve an optional Bearer token into an Actor (signed-in user, guest, or anonymous)."""
    if token is None:
        return Actor()
    return await _resolve_actor_from_token(token, session)


async def require_actor(
    actor: Annotated[Actor, Depends(get_current_actor)],
) -> Actor:
    """Require either a signed-in user or an identified guest token."""
    if actor.owner_id is None:
        raise CREDENTIALS_EXCEPTION
    return actor


async def get_current_user_optional(
    actor: Annotated[Actor, Depends(get_current_actor)],
) -> User | None:
    """Return the signed-in User if authenticated, or None for guests/anonymous callers."""
    return actor.user


ActorDep = Annotated[Actor, Depends(require_actor)]
CurrentUserDep = Annotated[User, Depends(get_current_user)]

