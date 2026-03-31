from dataclasses import dataclass
from ..values import OrderStatus


@dataclass(frozen=True)
class IntegrityCheckResult:
    """
    Result of an order integrity check.

    Compares cached order status with ledger-derived status.
    """

    is_consistent: bool
    cached_status: OrderStatus
    calculated_status: OrderStatus
