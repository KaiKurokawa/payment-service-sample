"""
Query use case for retrieving a single order with enriched financial data.
"""

from uuid import UUID

from ....domain.results import OrderResult
from ....infrastructure.persistence.repositories import OrderRepository


class GetOrder:
    """
    Returns detailed information about a specific order,
    including financial aggregates from the immutable ledger.
    """

    def __init__(self, order_repository: OrderRepository):
        self.order_repository = order_repository

    async def __call__(self, order_id: UUID) -> OrderResult | None:
        """
        Retrieve detailed order information including financial balances.
        """

        return await self.order_repository.get_by_id(order_id)
