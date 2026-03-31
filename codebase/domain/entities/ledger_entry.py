"""
Internal representation of a LedgerEntry for application use.

Represents an immutable financial journal entry, with type, amount,
and timestamps. Serves as the single source of truth for money movements
within the application domain.
"""

from uuid import UUID
from decimal import Decimal
from datetime import datetime

from ..values.ledger_entry_type import LedgerEntryType


class LedgerEntry:
    """
    Internal representation of a LedgerEntry for application use.
    """

    def __init__(
        self,
        id: int,
        order_id: UUID,
        payment_id: UUID,
        entry_type: LedgerEntryType,
        amount: Decimal,
        recorded_at: datetime,
    ):
        self.id = id
        self.order_id = order_id
        self.payment_id = payment_id
        self.entry_type = entry_type
        self.amount = amount
        self.recorded_at = recorded_at
