from dataclasses import dataclass
from datetime import datetime

from ..values.ledger_entry_type import LedgerEntryType


@dataclass(frozen=True)
class LedgerEntryResult:
    """
    Immutable representation of a ledger entry for read purposes.

    This is a projection used by application use cases.
    The ledger is the single source of truth for all monetary movements.
    """

    id: str
    order_id: str
    payment_id: str | None
    amount: str
    entry_type: LedgerEntryType
    created_at: datetime
