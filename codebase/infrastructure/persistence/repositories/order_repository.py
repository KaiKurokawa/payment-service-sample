"""
Uses the `order_balances` VIEW as the single source of truth
for all financial calculations and derived order state.
"""

from decimal import Decimal
from uuid import UUID

from asyncpg import Connection

from ....domain.results import IntegrityCheckResult, OrderResult
from ....domain.values import OrderStatus


class OrderRepository:
    """
    Repository responsible for retrieving order read models and health checks.
    """

    def __init__(self, database_connection: Connection):
        self._database_connection = database_connection

    async def get_by_id(self, order_id: UUID) -> OrderResult | None:
        """
        Retrieve a single order with its derived financial state.
        """

        query = """
            SELECT
                order_balances.order_id,
                order_balances.target_amount,
                order_balances.total_paid,
                order_balances.is_fully_settled,
                order_balances.calculated_status

            FROM order_balances
            WHERE order_balances.order_id = $1;
        """

        database_row = await self._database_connection.fetchrow(query, order_id)

        if database_row is None:
            return None

        return OrderResult(
            id=str(database_row["order_id"]),
            status=OrderStatus(database_row["calculated_status"]),
            total_amount=str(Decimal(database_row["target_amount"])),
            paid_amount=str(Decimal(database_row["total_paid"])),
            is_fully_settled=database_row["is_fully_settled"],
        )

    async def get_list(
        self,
        status: OrderStatus | None = None,
        is_fully_settled: bool | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[OrderResult]:
        """
        Retrieve a paginated list of orders using the financial projection view.
        """

        query = """
            SELECT
                order_balances.order_id,
                order_balances.target_amount,
                order_balances.total_paid,
                order_balances.is_fully_settled,
                order_balances.calculated_status

            FROM order_balances
            JOIN orders ON orders.id = order_balances.order_id
            WHERE ($1::order_status_type IS NULL OR order_balances.calculated_status = $1)
              AND ($2::boolean IS NULL OR order_balances.is_fully_settled = $2)

            ORDER BY orders.created_at DESC
            LIMIT $3 OFFSET $4;
        """

        database_rows = await self._database_connection.fetch(
            query,
            status.value if status else None,
            is_fully_settled,
            limit,
            offset,
        )

        return [
            OrderResult(
                id=str(database_row["order_id"]),
                status=OrderStatus(database_row["calculated_status"]),
                total_amount=str(Decimal(database_row["target_amount"])),
                paid_amount=str(Decimal(database_row["total_paid"])),
                is_fully_settled=database_row["is_fully_settled"],
            )
            for database_row in database_rows
        ]

    async def get_integrity_status(self, order_id: UUID) -> IntegrityCheckResult | None:
        """
        Compare cached order status with ledger-derived status.
        """

        query = """
            SELECT
                orders.current_status,
                order_balances.calculated_status

            FROM orders
            JOIN order_balances ON orders.id = order_balances.order_id
            WHERE orders.id = $1;
        """

        database_row = await self._database_connection.fetchrow(query, order_id)

        if database_row is None:
            return None

        cached_status = OrderStatus(database_row["current_status"])
        calculated_status = OrderStatus(database_row["calculated_status"])

        return IntegrityCheckResult(
            is_consistent=cached_status == calculated_status,
            cached_status=cached_status,
            calculated_status=calculated_status,
        )
