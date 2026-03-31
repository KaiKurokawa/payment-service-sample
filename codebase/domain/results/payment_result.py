from dataclasses import dataclass
from typing import Any

from ..values import PaymentStatus, PaymentMethod


@dataclass(frozen=True)
class PaymentResult:
    """
    Read model representing the business view of a payment.
    """

    id: str
    order_id: str
    amount: str
    method: PaymentMethod
    status: PaymentStatus
    external_metadata: dict[str, Any] | None
