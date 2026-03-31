from enum import Enum


class OrderStatus(str, Enum):
    """
    Business-level order payment status.

    This status is derived from financial ledger data and represents
    the settlement state of an order.
    """

    UNPAID = "unpaid"
    PARTIALLY_PAID = "partially_paid"
    PAID = "paid"
    OVERPAID = "overpaid"
