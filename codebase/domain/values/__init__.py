"""
Domain Enumerations for Payment & Ledger Core.

This module defines canonical enum types used across the application
to mirror database-level ENUMs and ensure semantic consistency between
the domain layer and the persistence layer.

All enums inherit from `str` to allow safe serialization, comparison,
and direct usage in SQL drivers, JSON payloads, and API schemas.

IMPORTANT:
- Enum values MUST stay in sync with database ENUM definitions.
- Changes here usually imply a database migration.
"""

from .ledger_entry_type import LedgerEntryType
from .order_status import OrderStatus
from .payment_method import PaymentMethod
from .payment_status import PaymentStatus
from .status_change_source import StatusChangeSource
