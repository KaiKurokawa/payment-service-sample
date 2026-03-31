from uuid import UUID
from datetime import datetime
from typing import Any

from ..values import PaymentStatus, StatusChangeSource


class PaymentStatusLog:
    """
    Domain entity representing a single payment status transition.
    """

    def __init__(
        self,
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
