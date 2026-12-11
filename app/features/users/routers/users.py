"""User profile endpoints."""

from fastapi import APIRouter, HTTPException, status
from sqlmodel import select

from app.core.deps import CurrentUserDep, SessionDep
from app.core.exceptions import raise_http_exception
from app.core.models.user import User
from app.core.schemas import BaseResponse
from app.core.security import hash_password
from app.core.services.credits import get_user_credit_balance
from app.features.users.schemas import CreditBalanceRead, UserPublic, UserUpdate

router = APIRouter(prefix="/users", tags=["users"])


@router.get(
    "/me",
    response_model=BaseResponse[UserPublic],
    summary="Get current user profile",
)
async def read_current_user(
    current_user: CurrentUserDep,
    session: SessionDep,
) -> BaseResponse[UserPublic]:
    """Return the authenticated user's profile including current credit balance."""
    try:
        balance = await get_user_credit_balance(session, current_user.id)
        profile = UserPublic.model_validate(current_user).model_copy(
            update={"credit_balance": balance}
        )
        return BaseResponse(
            detail="User profile retrieved",
            data=profile,
        )
    except HTTPException:
        raise
    except Exception as exc:
        raise_http_exception(exc)


@router.get(
    "/me/credits",
    response_model=BaseResponse[CreditBalanceRead],
    summary="Get current user credit balance",
)
async def read_current_user_credits(
    current_user: CurrentUserDep,
    session: SessionDep,
) -> BaseResponse[CreditBalanceRead]:
    """Return the authenticated user's current credit balance."""
    try:
        balance = await get_user_credit_balance(session, current_user.id)
        return BaseResponse(
            detail="Credit balance retrieved",
            data=CreditBalanceRead(credit_balance=balance),
        )
    except HTTPException:
        raise
    except Exception as exc:
        raise_http_exception(exc)


@router.patch(
    "/me",
    response_model=BaseResponse[UserPublic],
    summary="Update current user profile and recovery credentials",
)
async def update_current_user(
    payload: UserUpdate,
    current_user: CurrentUserDep,
    session: SessionDep,
) -> BaseResponse[UserPublic]:
    """Update email, full_name, or password for account recovery."""
    try:
        if payload.email is not None and payload.email != current_user.email:
            existing = await session.exec(select(User).where(User.email == payload.email))
            if existing.first() is not None:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Email is already registered",
                )
            current_user.email = payload.email

        if payload.full_name is not None:
            current_user.full_name = payload.full_name

        if payload.password is not None:
            current_user.hashed_password = hash_password(payload.password)

        session.add(current_user)
        await session.commit()
        await session.refresh(current_user)
        balance = await get_user_credit_balance(session, current_user.id)
        profile = UserPublic.model_validate(current_user).model_copy(
            update={"credit_balance": balance}
        )
        return BaseResponse(
            detail="User profile updated",
            data=profile,
        )
    except HTTPException:
        raise
    except Exception as exc:
        raise_http_exception(exc)
