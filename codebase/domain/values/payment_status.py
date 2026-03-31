from enum import Enum


class PaymentStatus(str, Enum):
    """
    Lifecycle statuses of a payment attempt.

    Represents technical and business states of interaction
    with a payment provider.
    """

    PENDING = "pending"
    HOLD = "hold"
    COMPLETED = "completed"
    FAILED = "failed"
    REFUNDED = "refunded"
