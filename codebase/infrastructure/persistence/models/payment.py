"""
Defines the Payment database model.
Represents a single payment intent linked to an order and external acquiring system.
The `external_metadata` JSONB field stores the full passport for the external payment
(bank_payment_id, tokens, etc.).
"""

from sqlalchemy import Column, Enum, ForeignKey, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import relationship

from ..base import BaseModel
from ....domain.values import PaymentMethod


class Payment(BaseModel):
    """
    Payment intent / passport for external acquiring or cash operations.
    """

    __tablename__ = "payments"

    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        server_default=func.gen_random_uuid(),
        comment="Primary key — UUID v4",
    )

    order_id = Column(
        UUID(as_uuid=True),
        ForeignKey("orders.id", ondelete="RESTRICT"),
        nullable=False,
        comment="Reference to the parent order",
    )

    method = Column(
        Enum(PaymentMethod, name="payment_method_type", native_enum=True),
        nullable=False,
        comment="Payment method: cash or acquiring",
    )

    external_metadata = Column(
        JSONB,
        nullable=False,
        server_default="{}",
        comment="Passport for external payment system (bank_payment_id, etc.)",
    )

    # Relationships
    order = relationship("Order", back_populates="payments")
    ledger_entries = relationship("LedgerEntry", back_populates="payment")
    status_logs = relationship("PaymentStatusLog", back_populates="payment")
