"""
Provides read-only access to the immutable financial ledger.
All data returned from this repository is derived directly from the 
`ledger_entries` table and mapped into domain read models.
"""

from decimal import Decimal
from uuid import UUID

from asyncpg import Connection

from ....domain.results import LedgerEntryResult
from ....domain.values import LedgerEntryType


class LedgerRepository:
    """
    Read-only repository for immutable ledger entries.
    """

    def __init__(self, database_connection: Connection):
        self._database_connection = database_connection

    async def get_by_order_id(self, order_id: UUID) -> list[LedgerEntryResult]:
        """
        Retrieve the full immutable financial history of an order.

        Arguments:
            order_id: Identifier of the order.

        Returns:
            Chronologically ordered list of ledger entry projections.
        """

        query = """
            SELECT
                ledger_entries.id,
                ledger_entries.order_id,
                ledger_entries.payment_id,
                ledger_entries.entry_type,
                ledger_entries.amount,
                ledger_entries.recorded_at

            FROM ledger_entries
            WHERE ledger_entries.order_id = $1
            ORDER BY recorded_at ASC;
        """

        database_rows = await self._database_connection.fetch(query, order_id)

        return [
            LedgerEntryResult(
                id=str(database_row["id"]),
                order_id=str(database_row["order_id"]),
                payment_id=str(database_row["payment_id"]),
                amount=str(Decimal(database_row["amount"])),
                entry_type=LedgerEntryType(database_row["entry_type"]),
                created_at=database_row["recorded_at"],
            )

            for database_row in database_rows
        ]
