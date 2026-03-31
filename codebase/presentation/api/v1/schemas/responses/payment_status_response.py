"""
API response schema for a payment status log entry.
Represents an immutable audit record of a payment status transition.
"""

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from ......domain.values import PaymentStatus, StatusChangeSource


class PaymentStatusResponse(BaseModel):
    """
    API-facing representation of a single payment status change record.

    This model exposes the full audit trail of payment state transitions,
    including their origin and raw provider responses when applicable.
    """

    id: int = Field(
        ...,
        description="Sequential identifier of the status log entry (BigInt identity column)."
    )

    payment_id: UUID = Field(
        ...,
        description="Identifier of the payment this status record belongs to."
    )

    status: PaymentStatus = Field(
        ...,
        description="Resulting payment status after the transition."
    )

    change_source: StatusChangeSource = Field(
        ...,
        description="Origin of the status change (external system, internal process, or manual action)."
    )

    raw_payload: dict[str, Any] | None = Field(
        None,
        description=(
            "Raw payload received from the external payment provider "
            "or internal diagnostic information related to the status change."
        ),
    )

    recorded_at: datetime = Field(
        ...,
        description="Timestamp when the status change was recorded."
    )

    model_config = ConfigDict(
        from_attributes=True,
        str_strip_whitespace=True,
        validate_assignment=True,
    )
