"""
Dependency Injection providers for FastAPI.

This module provides database connections (asyncpg) and use cases.
Repositories expect an asyncpg.Connection, not SQLAlchemy AsyncSession.
"""

from fastapi import Depends

from ..infrastructure.persistence.database import database as db
from ..application.use_cases.queries.get_order_list import GetOrderList
from ..application.use_cases.queries.get_order import GetOrder
from ..application.use_cases.queries.get_order_ledger import GetOrderLedger
from ..application.use_cases.queries.get_payment import GetPayment
from ..application.use_cases.queries.get_payment_history import GetPaymentHistory
from ..application.use_cases.queries.check_order_integrity import CheckOrderIntegrity

from ..application.use_cases.commands.initiate_payment_for_order import InitiatePaymentForOrder
from ..application.use_cases.commands.sync_payment_status import SyncPaymentStatus
from ..application.use_cases.commands.refund_payment import RefundPayment

from ..infrastructure.persistence.repositories.order_repository import OrderRepository
from ..infrastructure.persistence.repositories.payment_repository import PaymentRepository
from ..infrastructure.persistence.repositories.ledger_repository import LedgerRepository


# Database Connection Provider

async def get_db_connection():
    """
    FastAPI dependency that provides an asyncpg.Connection from the pool.
    Uses your Database manager (db).
    """
    async for connection in db.get_connection():
        yield connection


# Repository Providers

def get_order_repository(
    connection=Depends(get_db_connection)
) -> OrderRepository:
    """Provide OrderRepository with database connection."""
    return OrderRepository(connection)


def get_payment_repository(
    connection=Depends(get_db_connection)
) -> PaymentRepository:
    """Provide PaymentRepository with database connection."""
    return PaymentRepository(connection)


def get_ledger_repository(
    connection=Depends(get_db_connection)
) -> LedgerRepository:
    """Provide LedgerRepository with database connection."""
    return LedgerRepository(connection)


# Use Case Providers - Queries

def get_order_list_use_case(
    repo: OrderRepository = Depends(get_order_repository)
) -> GetOrderList:
    return GetOrderList(repo)


def get_order_use_case(
    repo: OrderRepository = Depends(get_order_repository)
) -> GetOrder:
    return GetOrder(repo)


def get_order_ledger_use_case(
    repo: LedgerRepository = Depends(get_ledger_repository)
) -> GetOrderLedger:
    return GetOrderLedger(repo)


def get_payment_use_case(
    repo: PaymentRepository = Depends(get_payment_repository)
) -> GetPayment:
    return GetPayment(repo)


def get_payment_history_use_case(
    repo: PaymentRepository = Depends(get_payment_repository)
) -> GetPaymentHistory:
    return GetPaymentHistory(repo)


def get_check_order_integrity_use_case(
    repo: OrderRepository = Depends(get_order_repository)
) -> CheckOrderIntegrity:
    return CheckOrderIntegrity(repo)


# Use Case Providers - Commands

def get_initiate_payment_use_case(
    payment_repo: PaymentRepository = Depends(get_payment_repository),
    # order_repo не используется в текущей реализации, но оставляем для будущего
) -> InitiatePaymentForOrder:
    return InitiatePaymentForOrder(payment_repo)


def get_sync_payment_status_use_case(
    repo: PaymentRepository = Depends(get_payment_repository)
) -> SyncPaymentStatus:
    return SyncPaymentStatus(repo)


def get_refund_payment_use_case(
    repo: PaymentRepository = Depends(get_payment_repository)
) -> RefundPayment:
    return RefundPayment(repo)