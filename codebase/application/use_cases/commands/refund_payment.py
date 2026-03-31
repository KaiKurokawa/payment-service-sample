"""
Command use case for initiating a refund.
"""

from uuid import UUID

from ....infrastructure.persistence.repositories import PaymentRepository
from ....presentation.api.v1.schemas.requests import RefundPaymentRequest


class RefundPayment:
    """
    Initiates a refund for a payment.
    Requires idempotency key to prevent duplicate refunds.
    On success a negative 'refund' ledger entry is created.
    """

    def __init__(self, payment_repository: PaymentRepository):
        self.payment_repository = payment_repository

    async def __call__(
        self,
        payment_id: UUID,
        request: RefundPaymentRequest,
        idempotency_key: UUID,
    ):
        """
        Initiate a refund for the payment.
        Idempotency is guaranteed by the provided key.
        """

        return await self.payment_repository.refund_payment(
            payment_id=payment_id,
            amount=request.amount,
            reason=request.reason,
            idempotency_key=idempotency_key,
        )
