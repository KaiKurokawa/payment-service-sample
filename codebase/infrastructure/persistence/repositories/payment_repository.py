"""
Handles payment read models, status history, and orchestration of mutations.
Implements safe transactions for moving money into the ledger.
"""

import json
from decimal import Decimal
from uuid import UUID

from asyncpg import Connection

from ....domain.results import PaymentResult, PaymentStatusLogResult
from ....domain.values import PaymentMethod, PaymentStatus, StatusChangeSource


class PaymentRepository:
    """
    Repository handling payment read models and state mutation transactions.
    """

    def __init__(self, database_connection: Connection):
        self._database_connection = database_connection

    async def get_by_id(self, payment_id: UUID) -> PaymentResult | None:
        """
        Retrieve a payment with its latest known status.
        """

        query = """
            SELECT
                payments.id,
                payments.order_id,
                payments.method,
                payments.external_metadata,

                COALESCE(
                    (
                        SELECT payment_status_logs.status
                        FROM payment_status_logs
                        WHERE payment_status_logs.payment_id = payments.id
                        ORDER BY payment_status_logs.recorded_at DESC
                        LIMIT 1
                    ),
                    'pending'
                ) AS latest_status

            FROM payments
            WHERE payments.id = $1;
        """

        row = await self._database_connection.fetchrow(query, payment_id)

        if row is None:
            return None

        return PaymentResult(
            id=str(row["id"]),
            order_id=str(row["order_id"]),
            amount="0.00",  # Amount is derived from ledger, not stored here
            method=PaymentMethod(row["method"]),
            status=PaymentStatus(row["latest_status"]),
            external_metadata=row["external_metadata"],
        )

    async def get_status_history(self, payment_id: UUID) -> list[PaymentStatusLogResult]:
        """
        Retrieve full chronological history of status changes.
        """
        query = """
            SELECT
                id,
                payment_id,
                status,
                change_source,
                raw_payload,
                recorded_at
            FROM payment_status_logs
            WHERE payment_id = $1
            ORDER BY recorded_at ASC;
        """

        rows = await self._database_connection.fetch(query, payment_id)

        return [
            PaymentStatusLogResult(
                id=row["id"],
                payment_id=row["payment_id"],  # UUID уже готов
                status=PaymentStatus(row["status"]),
                change_source=StatusChangeSource(row["change_source"]),
                raw_payload=json.loads(row["raw_payload"]) if row["raw_payload"] else None,
                recorded_at=row["recorded_at"],
            )
            for row in rows
        ]

    async def initiate_payment(
        self,
        order_id: UUID,
        amount: str,
        method: str,
        idempotency_key: UUID,
    ) -> dict:
        """
        Creates a new payment intent with an initial 'pending' status.
        Enforces idempotency using the key stored in external_metadata.
        """

        # 1. Idempotency Check
        check_query = """
            SELECT id
            FROM payments
            WHERE external_metadata->>'idempotency_key' = $1;
        """

        existing_id = await self._database_connection.fetchval(
            check_query,
            str(idempotency_key),
        )

        if existing_id:
            return {
                "payment_id": str(existing_id),
                "status": "pending",
                "message": "Duplicate handled",
            }

        metadata = json.dumps({"idempotency_key": str(idempotency_key)})

        async with self._database_connection.transaction():
            payment_query = """
                INSERT INTO payments (order_id, method, external_metadata)
                VALUES ($1, $2, $3::jsonb)
                RETURNING id;
            """

            payment_id = await self._database_connection.fetchval(
                payment_query,
                order_id,
                method,
                metadata,
            )

            log_query = """
                INSERT INTO payment_status_logs (
                    payment_id,
                    status,
                    change_source,
                    raw_payload
                )
                VALUES ($1, 'pending', 'internal', $2::jsonb);
            """

            await self._database_connection.execute(
                log_query,
                payment_id,
                json.dumps({"info": "Payment initiated"}),
            )

        return {
            "payment_id": str(payment_id),
            "status": "pending",
        }

    async def sync_status(self, payment_id: UUID) -> PaymentResult:
        """
        Forces a mock sync with acquiring.
        If payment is successful, it adds to status_logs AND ledger.
        """

        # In a real system, you would call an external Bank API here.
        # Let's assume the sync decides the payment is 'completed'.
        async with self._database_connection.transaction():
            payment_query = """
                SELECT order_id, method
                FROM payments
                WHERE id = $1
                FOR UPDATE;
            """

            payment = await self._database_connection.fetchrow(
                payment_query,
                payment_id,
            )

            log_query = """
                INSERT INTO payment_status_logs (
                    payment_id,
                    status,
                    change_source,
                    raw_payload
                )
                VALUES ($1, 'completed', 'external', $2::jsonb);
            """

            await self._database_connection.execute(
                log_query,
                payment_id,
                json.dumps({"bank_status": "SUCCESS"}),
            )

            ledger_query = """
                INSERT INTO ledger_entries (
                    order_id,
                    payment_id,
                    entry_type,
                    amount
                )
                VALUES ($1, $2, 'deposit', $3);
            """

            await self._database_connection.execute(
                ledger_query,
                payment["order_id"],
                payment_id,
                Decimal("100.00"),
            )

        return await self.get_by_id(payment_id)  # type: ignore

    async def refund_payment(
        self,
        payment_id: UUID,
        amount: str,
        reason: str,
        idempotency_key: UUID,
    ) -> PaymentResult:
        """
        Creates a negative ledger entry and registers a refund status log.
        """

        async with self._database_connection.transaction():
            payment_query = """
                SELECT order_id
                FROM payments
                WHERE id = $1
                FOR UPDATE;
            """

            payment = await self._database_connection.fetchrow(
                payment_query,
                payment_id,
            )

            log_query = """
                INSERT INTO payment_status_logs (
                    payment_id,
                    status,
                    change_source,
                    raw_payload
                )
                VALUES ($1, 'refunded', 'internal', $2::jsonb);
            """

            await self._database_connection.execute(
                log_query,
                payment_id,
                json.dumps({
                    "reason": reason,
                    "idempotency_key": str(idempotency_key),
                }),
            )

            # 2. Write negative money to the Ledger.
            refund_amount = -abs(Decimal(amount))

            ledger_query = """
                INSERT INTO ledger_entries (
                    order_id,
                    payment_id,
                    entry_type,
                    amount
                )
                VALUES ($1, $2, 'refund', $3);
            """

            await self._database_connection.execute(
                ledger_query,
                payment["order_id"],
                payment_id,
                refund_amount,
            )

        return await self.get_by_id(payment_id)  # type: ignore
