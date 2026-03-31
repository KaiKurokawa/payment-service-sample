"""
Defines the LedgerEntry model — the immutable financial journal.
This is the single source of truth for all money movements.
The table is protected by a BEFORE UPDATE/DELETE trigger that raises an exception.
Only INSERT operations are allowed.
"""

from sqlalchemy import Column, BigInteger, DateTime, Enum, Numeric, ForeignKey, Identity, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from ..base import BaseModel
from ....domain.values import LedgerEntryType


class LedgerEntry(BaseModel):
    """
    Immutable financial journal entry (deposit, refund, correction).
    """

    __tablename__ = "ledger_entries"

    id = Column(
        BigInteger,
        Identity(always=True, start=1, increment=1),
        primary_key=True,
        comment="Sequential BigInt identity column",
    )

    order_id = Column(
        UUID(as_uuid=True),
        ForeignKey("orders.id", ondelete="RESTRICT"),
        nullable=False,
    )

    payment_id = Column(
        UUID(as_uuid=True),
        ForeignKey("payments.id", ondelete="RESTRICT"),
        nullable=False,
    )

    entry_type = Column(
        Enum(LedgerEntryType, name="ledger_entry_type", native_enum=True),
        nullable=False,
        comment="Business reason for the movement",
    )

    amount = Column(
        Numeric(precision=14, scale=2),
        nullable=False,
        comment="Signed delta: positive = inflow, negative = outflow",
    )

    recorded_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    # Relationships
    order = relationship("Order", back_populates="ledger_entries")
    payment = relationship("Payment", back_populates="ledger_entries")
