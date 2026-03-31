"""
Query use case for retrieving a single payment passport.
"""

from uuid import UUID

from ....domain.results import PaymentResult
from ....infrastructure.persistence.repositories import PaymentRepository


class GetPayment:
    """
    Returns the payment passport including external_metadata.
    """

    def __init__(self, payment_repository: PaymentRepository):
        self.payment_repository = payment_repository

    async def __call__(self, payment_id: UUID) -> PaymentResult | None:
        """
        Retrieve payment passport including external_metadata.
        """

        return await self.payment_repository.get_by_id(payment_id)
