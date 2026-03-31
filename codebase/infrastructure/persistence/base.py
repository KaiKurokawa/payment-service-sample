"""
Defines the abstract base model and common fields for all ORM models in the database layer.
This module introduces `BaseModel`, which provides a unified structure
for all persistent entities using standard PostgreSQL UUID v4 primary keys
(for business entities) or BigInt identity columns (for immutable logs).
All ORM models should inherit from `BaseModel` to ensure consistency across:
    - Timestamps (`created_at`, `recorded_at`, `updated_at` where applicable)
    - Proper PostgreSQL type handling
This design improves traceability and aligns with the immutable ledger architecture.
"""

from sqlalchemy import Column, DateTime, func
from sqlalchemy.orm import declarative_base

Base = declarative_base()


class BaseModel(Base):
    """
    Abstract base class for all ORM models with common timestamp support.
    """

    __abstract__ = True

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
