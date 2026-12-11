"""Helpers for querying and mutating the user credit ledger."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from sqlalchemy import func
from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession

from app.core.models.credit import CreditLedger


class InsufficientCreditsError(RuntimeError):
    """Raised when a user does not have enough credits for an operation."""


async def get_user_credit_balance(session: AsyncSession, user_id: UUID) -> int:
    """Return the user's current credit balance as SUM(credit_ledger.amount)."""
    stmt = select(func.coalesce(func.sum(CreditLedger.amount), 0)).where(
        CreditLedger.user_id == user_id
    )
    res = await session.exec(stmt)
    return int(res.one() or 0)


async def record_credit_entry(
    session: AsyncSession,
    *,
    user_id: UUID,
    amount: int,
    transaction_type: str = "adjustment",
    reason: str | None = None,
    reference_type: str | None = None,
    reference_id: UUID | None = None,
    idempotency_key: str | None = None,
    metadata: dict[str, Any] | None = None,
) -> CreditLedger:
    """Append a credit ledger entry (positive for grant/purchase/refund, negative for spend)."""
    if amount == 0:
        raise ValueError("Credit ledger amount must be non-zero.")
    tx_type = transaction_type.strip().lower()
    if not tx_type:
        raise ValueError("transaction_type must not be empty.")
    if tx_type == "spend" and amount > 0:
        raise ValueError("Spend entries must have a negative amount.")
    if tx_type in {"grant", "purchase", "refund"} and amount < 0:
        raise ValueError(f"{tx_type} entries must have a positive amount.")

    entry = CreditLedger(
        user_id=user_id,
        amount=amount,
        transaction_type=tx_type,
        reason=reason,
        reference_type=reference_type,
        reference_id=reference_id,
        idempotency_key=idempotency_key,
        metadata_json=metadata or {},
    )
    session.add(entry)
    await session.flush()
    return entry


async def spend_credits(
    session: AsyncSession,
    *,
    user_id: UUID,
    amount: int,
    reason: str | None = None,
    reference_type: str | None = None,
    reference_id: UUID | None = None,
    idempotency_key: str | None = None,
    metadata: dict[str, Any] | None = None,
) -> CreditLedger:
    """Deduct *amount* (> 0) credits from *user_id* by inserting a -amount ledger row."""
    if amount <= 0:
        raise ValueError("Spend amount must be positive.")

    balance = await get_user_credit_balance(session, user_id)
    if balance < amount:
        raise InsufficientCreditsError(
            f"Insufficient credits: balance is {balance}, required {amount}."
        )

    return await record_credit_entry(
        session,
        user_id=user_id,
        amount=-amount,
        transaction_type="spend",
        reason=reason,
        reference_type=reference_type,
        reference_id=reference_id,
        idempotency_key=idempotency_key,
        metadata=metadata,
    )

