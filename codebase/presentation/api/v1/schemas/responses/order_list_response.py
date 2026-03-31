"""
Defines the API response model for a list of orders.
"""

from pydantic import BaseModel, ConfigDict, Field

from .order_response import OrderResponse


class OrderListResponse(BaseModel):
    """
    API-facing representation of a paginated list of orders.
    """

    items: list[OrderResponse] = Field(
        ...,
        description="List of orders for the current page.",
    )

    total: int = Field(
        ...,
        description="Total number of orders matching the query (across all pages).",
    )

    model_config = ConfigDict(
        from_attributes=True,
        str_strip_whitespace=True,
        validate_assignment=True,
    )
