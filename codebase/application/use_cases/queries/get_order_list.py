"""
Query use case for listing orders with optional filters.
Data is sourced from the `order_balances` view for real-time financial accuracy.
"""

from ....domain.results import OrderResult
from ....domain.values import OrderStatus
from ....infrastructure.persistence.repositories import OrderRepository


class GetOrderList:
    """
    Returns a paginated list of orders with their current financial state.
    Data is sourced from the order_balances view for real-time accuracy.
    """

    def __init__(self, order_repository: OrderRepository):
        self.order_repository = order_repository

    async def __call__(
        self,
        status: OrderStatus | None = None,
        is_fully_settled: bool | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[OrderResult]:
        """
        Retrieve list of orders matching optional filter criteria.
        """

        return await self.order_repository.get_list(
            status=status,
            is_fully_settled=is_fully_settled,
            limit=limit,
            offset=offset,
        )
