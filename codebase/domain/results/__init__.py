"""
Domain read models (results) for use cases.

These classes are immutable and represent derived or projected business state.
They are used as output from repositories or services to use cases.
"""

from .integrity_check_result import IntegrityCheckResult
from .ledger_entry_result import LedgerEntryResult
from .order_result import OrderResult
from .payment_result import PaymentResult
from .payment_status_log_result import PaymentStatusLogResult
