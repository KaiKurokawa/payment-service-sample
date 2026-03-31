"""
Defines the request schema for refund operations.
"""

from pydantic import BaseModel, ConfigDict, Field


class RefundPaymentRequest(BaseModel):
    """
    Request schema for initiating a refund.
    Amounts are passed as strings to prevent floating-point precision issues.
    The amount must be positive; the system will record it as a negative ledger entry.
    """

    amount: str = Field(
        ...,
        description="Refund amount as a string (e.g. '500.00'). Must be positive.",
    )

    reason: str | None = Field(
        None,
        description="Optional reason for the refund (for audit and external system).",
    )

    model_config = ConfigDict(
        from_attributes=True,
        str_strip_whitespace=True,
        validate_assignment=True,
    )
