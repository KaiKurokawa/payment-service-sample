"""
API response schema for a single Payment resource.
Represents an immutable payment passport exposed to external consumers.
"""

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from ......domain.values import PaymentMethod


class PaymentResponse(BaseModel):
    """
    API-facing representation of a payment passport.

    Contains all information required to identify the payment and
    correlate it with external acquiring or banking systems.
    """

    id: UUID = Field(
        ...,
        description="Internal UUID of the payment."
    )

    order_id: UUID = Field(
        ...,
        description="Identifier of the order this payment belongs to."
    )

    method: PaymentMethod = Field(
        ...,
        description="Payment method used for this payment."
    )

    external_metadata: dict[str, Any] = Field(
        default_factory=dict,
        description=(
            "Opaque metadata for external payment systems "
            "(e.g. bank_payment_id, provider references, reconciliation data)."
        ),
    )

    created_at: datetime = Field(
        ...,
        description="Timestamp when the payment record was created."
    )

    model_config = ConfigDict(
        from_attributes=True,
        str_strip_whitespace=True,
        validate_assignment=True,
    )
