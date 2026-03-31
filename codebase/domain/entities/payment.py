"""
Internal representation of a Payment for application use.

Captures the payment intent, method, external metadata, and status logs.
Used internally to process business logic without relying on database models.
"""

from uuid import UUID
from decimal import Decimal
from typing import Any

from .payment_status_log import PaymentStatusLog
from ..values.payment_method import PaymentMethod


class Payment:
    """
    Internal representation of a Payment for application use.
    """

    def __init__(
        self,
        id: UUID,
        order_id: UUID,
        amount: Decimal,
        method: PaymentMethod,
        external_metadata: dict[str, Any],
        status_logs: list[PaymentStatusLog],
    ):
        self.id = id
        self.order_id = order_id
        self.amount = amount
        self.method = method
        self.external_metadata = external_metadata
        self.status_logs = status_logs
