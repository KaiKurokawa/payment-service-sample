from enum import Enum


class StatusChangeSource(str, Enum):
    """
    Source of a payment status change.

    Used for auditability and traceability of state transitions.
    """

    MANUAL = "manual"
    EXTERNAL = "external"
    INTERNAL = "internal"
