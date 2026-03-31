"""
Internal representation of an Order for application use.

This class captures the business state of a customer order, including
total amount, current payment status, associated payments, and
ledger entries. It is used solely within the domain/application layer
and is independent of ORM or API layers.
"""

from uuid import UUID
from decimal import Decimal

from .payment import Payment
from .ledger_entry import LedgerEntry

from ..values.order_status import OrderStatus


class Order:
    """
    Internal representation of an Order for application use.
    Does not depend on ORM.
    """

    def __init__(
        self,
        id: UUID,
        total_amount: Decimal,
        current_status: OrderStatus,
        payments: list[Payment],
        ledger_entries: list[LedgerEntry],
    ):
        self.id = id
        self.total_amount = total_amount
        self.current_status = current_status
        self.payments = payments
        self.ledger_entries = ledger_entries
