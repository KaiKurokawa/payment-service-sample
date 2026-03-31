"""
Defines the API response schema for a single Order resource.
Combines core order data with financial aggregates from the order_balances view.
"""

from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from ......domain.values import OrderStatus


class OrderFinancials(BaseModel):
    """
    Financial snapshot of an order calculated from the immutable ledger.
    """

    target_amount: Decimal = Field(
        ..., description="Original total order amount."
    )

    total_paid: Decimal = Field(
        ..., description="Total amount successfully paid (ledger sum)."
    )

    remaining_amount: Decimal = Field(
        ..., description="Remaining amount to be paid (always >= 0)."
    )

    is_fully_settled: bool = Field(
        ..., description="True if the order is fully paid."
    )

    model_config = ConfigDict(
        from_attributes=True,
        str_strip_whitespace=True,
        validate_assignment=True,
    )


class OrderResponse(BaseModel):
    """
    API-facing representation of an order enriched with financial data.
    The source of truth for balances is the immutable ledger_entries table.
    """

    order_id: UUID = Field(..., description="Internal UUID of the order.")

    total_amount: Decimal = Field(
        ..., description="Original total amount of the order."
    )

    current_status: OrderStatus = Field(
        ..., description="Cached order status (denormalized)."
    )

    financials: OrderFinancials = Field(
        ..., description="Real-time financial aggregates."
    )

    created_at: datetime = Field(
        ..., description="Order creation timestamp."
    )

    updated_at: datetime = Field(
        ..., description="Last update timestamp."
    )

    model_config = ConfigDict(
        from_attributes=True,
        str_strip_whitespace=True,
        validate_assignment=True,
    )
