"""
Command use case for initiating a new payment attempt on an order.
Handles idempotency using the X-Idempotency-Key header.
"""

from uuid import UUID

from ....infrastructure.persistence.repositories import PaymentRepository
from ....presentation.api.v1.schemas.requests import InitiatePaymentRequest


class InitiatePaymentForOrder:
    """
    Creates a new payment record and initial status log (pending).
    Idempotency is enforced via the provided key.
    """

    def __init__(self, payment_repository: PaymentRepository):
        self.payment_repository = payment_repository

    async def __call__(
        self,
        order_id: UUID,
        request: InitiatePaymentRequest,
        idempotency_key: UUID,
    ):
        """
        Initiate a new payment attempt for the order.
        Idempotency is guaranteed by the provided key.
        """

        return await self.payment_repository.initiate_payment(
            order_id=order_id,
            amount=request.amount,
            method=request.method,
            idempotency_key=idempotency_key,
        )
