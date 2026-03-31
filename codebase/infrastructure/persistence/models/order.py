"""
Defines the Order database model — the main business entity in the payment core.
Represents a customer order that serves as the basis for all payments.
The `current_status` field is denormalized and automatically synchronized
by a database trigger from the immutable ledger_entries table.
"""

from sqlalchemy import Column, DateTime, Enum, Numeric, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from ..base import BaseModel
from ....domain.values import OrderStatus


class Order(BaseModel):
    """
    Customer order with financial state (source of truth is ledger_entries).
    """

    __tablename__ = "orders"

    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        server_default=func.gen_random_uuid(),
        comment="Primary key — UUID v4",
    )

    total_amount = Column(
        Numeric(precision=14, scale=2),
        nullable=False,
        comment="Total order amount (positive domain)",
    )

    current_status = Column(
        Enum(OrderStatus, name="order_status_type", native_enum=True),
        nullable=False,
        default=OrderStatus.UNPAID,
        server_default="unpaid",
        comment="Denormalized current status (updated by trigger)",
    )

    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
        comment="Last modification timestamp",
    )

    # Relationships
    payments = relationship("Payment", back_populates="order", cascade="all, delete-orphan")
    ledger_entries = relationship("LedgerEntry", back_populates="order")
