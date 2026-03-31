"""
Diagnostic query use case: Check consistency between cached and calculated status.
"""

from uuid import UUID

from ....domain.results import IntegrityCheckResult
from ....infrastructure.persistence.repositories import OrderRepository


class CheckOrderIntegrity:
    """
    Compares the denormalized `orders.current_status` with the calculated status
    from the `order_balances` view (ledger-based).
    """

    def __init__(self, order_repository: OrderRepository):
        self.order_repository = order_repository

    async def __call__(self, order_id: UUID) -> IntegrityCheckResult | None:
        """
        Verify consistency between cached status and ledger calculation.
        Returns an IntegrityCheckResult object.
        """

        return await self.order_repository.get_integrity_status(order_id)
