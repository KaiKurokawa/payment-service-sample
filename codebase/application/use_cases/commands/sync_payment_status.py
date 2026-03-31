"""
Command use case for forcing synchronization with external acquiring system.
"""

from uuid import UUID

from ....infrastructure.persistence.repositories import PaymentRepository


class SyncPaymentStatus:
    """
    Forces a status check with the external acquiring system (bank).
    If the payment is completed, a ledger entry is created
    (business logic lives in the repository/service layer).
    """

    def __init__(self, payment_repository: PaymentRepository):
        self.payment_repository = payment_repository

    async def __call__(self, payment_id: UUID):
        """
        Force synchronization with external acquiring system.
        On success a ledger entry may be created and order status updated via trigger.
        """

        return await self.payment_repository.sync_status(payment_id)
