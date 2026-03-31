"""
Defines the PaymentStatusLog model — the audit trail of all payment status changes.
Stores every transition (pending → hold → completed → refunded, etc.)
with the source of the change and raw payload from the acquiring system.
"""

from sqlalchemy import Column, BigInteger, DateTime, Enum, ForeignKey, Identity, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import relationship

from ..base import BaseModel
from ....domain.values import PaymentStatus, StatusChangeSource


class PaymentStatusLog(BaseModel):
    """
    Audit log of every status change for a payment.
    """

    __tablename__ = "payment_status_logs"

    id = Column(
        BigInteger,
        Identity(always=True, start=1, increment=1),
        primary_key=True,
        comment="Sequential BigInt identity column",
    )

    payment_id = Column(
        UUID(as_uuid=True),
        ForeignKey("payments.id", ondelete="RESTRICT"),
        nullable=False,
    )

    status = Column(
        Enum(PaymentStatus, name="payment_status_type", native_enum=True),
        nullable=False,
        comment="Current payment status",
    )

    change_source = Column(
        Enum(StatusChangeSource, name="status_change_source_type", native_enum=True),
        nullable=False,
        comment="Source of the status change: manual, external, internal",
    )

    raw_payload = Column(
        JSONB,
        nullable=True,
        comment="Raw response from bank/acquiring or error details",
    )

    recorded_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    # Relationships
    payment = relationship("Payment", back_populates="status_logs")
