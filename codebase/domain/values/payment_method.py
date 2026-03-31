from enum import Enum


class PaymentMethod(str, Enum):
    """
    Supported payment methods.
    """

    CASH = "cash"
    ACQUIRING = "acquiring"
