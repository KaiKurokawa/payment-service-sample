"""
Query use case for retrieving the immutable audit trail of an order.
"""

from uuid import UUID

from ....domain.results import LedgerEntryResult
from ....infrastructure.persistence.repositories import LedgerRepository


class GetOrderLedger:
    """
    Returns the full immutable ledger entries for a given order.
    This is the single source of truth for all money movements.
    """

    def __init__(self, ledger_repository: LedgerRepository):
        self.ledger_repository = ledger_repository

    async def __call__(self, order_id: UUID) -> list[LedgerEntryResult]:
        """
        Retrieve the immutable ledger entries for the order (full audit trail).
        """

        return await self.ledger_repository.get_by_order_id(order_id)
