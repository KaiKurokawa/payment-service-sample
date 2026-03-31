"""
Defines the request schema for initiating a payment.
"""

from pydantic import BaseModel, ConfigDict, Field

from ......domain.values import PaymentMethod


class InitiatePaymentRequest(BaseModel):
    """
    Request schema for initiating a payment attempt.
    Money amounts are passed as strings to prevent floating-point precision issues.
    """

    amount: str = Field(
        ...,
        description="Payment amount as string (e.g. '1500.00'). Must be positive.",
    )

    method: PaymentMethod = Field(
        ...,
        description="Payment method: cash or acquiring.",
    )

    model_config = ConfigDict(
        from_attributes=True,
        str_strip_whitespace=True,
        validate_assignment=True,
    )
