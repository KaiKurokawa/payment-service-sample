from enum import Enum


class LedgerEntryType(str, Enum):
    """
    Types of financial ledger entries.

    Describes the business reason for a ledger movement.
    The monetary direction is defined by the sign of the amount.
    """

    DEPOSIT = "deposit"
    REFUND = "refund"
    CORRECTION = "correction"
