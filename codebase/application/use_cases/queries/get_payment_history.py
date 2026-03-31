"""
Query use case for retrieving the full status history of a payment.
"""

from uuid import UUID

from ....domain.results import PaymentStatusLogResult
from ....infrastructure.persistence.repositories import PaymentRepository


class GetPaymentHistory:
    """
    Returns the complete chronological history of status changes for a payment.
    """

    def __init__(self, payment_repository: PaymentRepository):
        self.payment_repository = payment_repository

    async def __call__(self, payment_id: UUID) -> list[PaymentStatusLogResult]:
        """
        Retrieve full chronological history of status changes for the payment.
        """

        return await self.payment_repository.get_status_history(payment_id)
