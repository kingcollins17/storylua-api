"""User profile endpoints."""

from fastapi import APIRouter

from app.core.deps import CurrentUserDep
from app.features.users.schemas import UserPublic

router = APIRouter(prefix="/users", tags=["users"])


@router.get("/me", response_model=UserPublic, summary="Get current user profile")
async def read_current_user(
    current_user: CurrentUserDep,
) -> UserPublic:
    """Return the authenticated user's profile."""
    return UserPublic.model_validate(current_user)

