"""
Domain read model for a payment status log entry.
"""

from datetime import datetime
from typing import Any
from uuid import UUID

from ..values import PaymentStatus, StatusChangeSource


class PaymentStatusLogResult:
    """
    Read-only projection of a payment status transition.
    """

    def __init__(
        self,
        *,
        id: int,
        payment_id: UUID,
        status: PaymentStatus,
        change_source: StatusChangeSource,
        raw_payload: dict[str, Any] | None,
        recorded_at: datetime,
    ):
        self.id = id
        self.payment_id = payment_id
        self.status = status
        self.change_source = change_source
        self.raw_payload = raw_payload
        self.recorded_at = recorded_at
