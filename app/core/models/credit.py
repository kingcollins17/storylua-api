"""Database model for the append-only user credit ledger."""

from __future__ import annotations

import uuid

from sqlalchemy import CheckConstraint, Column, Index
from sqlalchemy.dialects.postgresql import JSONB
from sqlmodel import Field

from app.core.models.base import BaseModel


class CreditLedger(BaseModel, table=True):
    """Append-only ledger of user credit grants (+) and spends (-).

    A user's current credit balance is `SUM(amount)` across their ledger rows.
    """

    __tablename__ = "credit_ledger"
    __table_args__ = (
        Index("ix_credit_ledger_user_created", "user_id", "created_at"),
        CheckConstraint("amount <> 0", name="ck_credit_ledger_nonzero_amount"),
    )

    user_id: uuid.UUID = Field(foreign_key="users.id", index=True)
    amount: int
    transaction_type: str = Field(default="adjustment", index=True, max_length=64)
    reason: str | None = Field(default=None, max_length=255)
    reference_type: str | None = Field(default=None, max_length=64)
    reference_id: uuid.UUID | None = Field(default=None, index=True)
    idempotency_key: str | None = Field(
        default=None,
        unique=True,
        index=True,
        max_length=128,
    )
    metadata_json: dict = Field(
        default_factory=dict,
        sa_column=Column(JSONB, nullable=False, server_default="{}"),
    )

