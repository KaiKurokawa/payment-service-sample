"""
Defines the response schema for a ledger entry (immutable financial record).
"""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from ......domain.values import LedgerEntryType


class LedgerEntryResponse(BaseModel):
    """
    API representation of a single immutable ledger entry.
    This is the single source of truth for all money movements.
    """

    id: int = Field(..., description="Sequential ID (BigInt identity column).")
    order_id: UUID = Field(..., description="Associated order ID.")

    payment_id: UUID | None = Field(
        None,
        description="Associated payment ID (nullable for non-payment entries).",
    )

    entry_type: LedgerEntryType = Field(
        ...,
        description="Type of ledger entry: deposit, refund, correction.",
    )

    amount: str = Field(
        ...,
        description="Signed amount (positive = inflow, negative = outflow).",
    )

    recorded_at: datetime = Field(
        ...,
        description="Timestamp when the entry was recorded.",
    )

    model_config = ConfigDict(
        from_attributes=True,
        str_strip_whitespace=True,
        validate_assignment=True,
    )
