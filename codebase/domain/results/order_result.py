from dataclasses import dataclass

from ..values import OrderStatus


@dataclass(frozen=True)
class OrderResult:
    """
    Internal representation of an order with derived financial state.

    This model is used by application use cases and must NOT depend on
    ORM models or API schemas.
    """

    id: str
    status: OrderStatus
    total_amount: str
    paid_amount: str
    is_fully_settled: bool
