"""
Order API endpoints for retrieving and managing order financial state.
Provides operations for:
- listing orders with optional filters and pagination,
- retrieving a specific order with enriched financial data,
- accessing the immutable ledger (audit trail) of an order,
- initiating a new payment attempt for an order,
- performing an integrity check between cached and calculated status.
"""

from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, Query, status

# Use case classes (type hints)
from .....application.use_cases.commands.initiate_payment_for_order import (
    InitiatePaymentForOrder,
)
from .....application.use_cases.queries.check_order_integrity import (
    CheckOrderIntegrity,
)
from .....application.use_cases.queries.get_order import GetOrder
from .....application.use_cases.queries.get_order_ledger import GetOrderLedger
from .....application.use_cases.queries.get_order_list import GetOrderList

# Domain values
from .....domain.results import (
    IntegrityCheckResult,
    LedgerEntryResult,
    OrderResult,
)
from .....domain.values import OrderStatus

# Dependency providers
from .....infrastructure.dependencies import (
    get_check_order_integrity_use_case,
    get_initiate_payment_use_case,
    get_order_ledger_use_case,
    get_order_list_use_case,
    get_order_use_case,
)

# Request / Response schemas
from ..schemas.requests import InitiatePaymentRequest
from ..schemas.responses import (
    LedgerEntryResponse,
    OrderFinancials,
    OrderListResponse,
    OrderResponse,
)

router = APIRouter(prefix="/orders", tags=["orders"])


# region Helpers

# region Private mappers

def _map_order_result_to_response(result: OrderResult) -> OrderResponse:
    """
    Map domain OrderResult to API OrderResponse.
    """

    return OrderResponse(
        order_id=UUID(result.id),
        total_amount=result.total_amount,
        current_status=result.status,
        financials=OrderFinancials(
            target_amount=result.total_amount,
            total_paid=result.paid_amount,
            remaining_amount="0.00",           # TODO: calculate properly later
            is_fully_settled=result.is_fully_settled,
        ),

        # Safe defaults for missing timestamps in domain model
        created_at=datetime.utcnow(),   # temporary default
        updated_at=datetime.utcnow(),   # temporary default
    )


def _map_ledger_entry_result_to_response(entry: LedgerEntryResult) -> LedgerEntryResponse:
    """
    Map domain LedgerEntryResult to API LedgerEntryResponse.
    """

    return LedgerEntryResponse(
        id=int(entry.id),
        order_id=UUID(entry.order_id),
        payment_id=UUID(entry.payment_id) if entry.payment_id else None,
        entry_type=entry.entry_type,
        amount=entry.amount,
        recorded_at=entry.created_at,
    )

# endregion

# endregion


# region Routes

# region Collections

@router.get("/", response_model=OrderListResponse)
async def get_order_list(
    status: OrderStatus | None = Query(None, description="Filter by order status."),
    is_fully_settled: bool | None = Query(None, description="Filter by fully settled orders."),
    limit: int = Query(100, ge=1, le=1000, description="Maximum number of orders to return."),
    offset: int = Query(0, ge=0, description="Pagination offset."),
    use_case: GetOrderList = Depends(get_order_list_use_case),
) -> OrderListResponse:
    """
    List orders matching optional filter criteria.
    """

    results: list[OrderResult] = await use_case(
        status=status,
        is_fully_settled=is_fully_settled,
        limit=limit,
        offset=offset,
    )

    items = [_map_order_result_to_response(r) for r in results]

    return OrderListResponse(items=items, total=len(items))

# endregion

# region Direct Access

@router.get("/{order_id}", response_model=OrderResponse)
async def get_order(
    order_id: UUID,
    use_case: GetOrder = Depends(get_order_use_case),
) -> OrderResponse:
    """
    Retrieve detailed order information including financial balances.
    """

    result: OrderResult | None = await use_case(order_id)

    if not result:
        raise HTTPException(status_code=404, detail="Order not found")
    return _map_order_result_to_response(result)


@router.get("/{order_id}/ledger", response_model=list[LedgerEntryResponse])
async def get_order_ledger(
    order_id: UUID,
    use_case: GetOrderLedger = Depends(get_order_ledger_use_case),
) -> list[LedgerEntryResponse]:
    """
    Retrieve the immutable ledger entries for the order.
    """

    results: list[LedgerEntryResult] = await use_case(order_id)
    return [_map_ledger_entry_result_to_response(r) for r in results]

# endregion

# region Commands

@router.post(
    "/{order_id}/payments",
    response_model=dict,
    status_code=status.HTTP_201_CREATED,
)
async def initiate_payment_for_order(
    order_id: UUID,
    request: InitiatePaymentRequest,
    x_idempotency_key: UUID = Header(..., alias="X-Idempotency-Key"),
    use_case: InitiatePaymentForOrder = Depends(get_initiate_payment_use_case),
) -> dict:
    """
    Initiate a new payment attempt for the order.
    """

    result = await use_case(order_id, request, idempotency_key=x_idempotency_key)

    return {"payment_id": str(result.id) if hasattr(result, 'id') else None, "status": "created"}

# endregion

# region Diagnostic

@router.get("/{order_id}/integrity-check", response_model=dict)
async def check_order_integrity(
    order_id: UUID,
    use_case: CheckOrderIntegrity = Depends(get_check_order_integrity_use_case),
) -> dict:
    """
    Verify consistency between cached and calculated status.
    """

    result: IntegrityCheckResult = await use_case(order_id)

    if result.is_consistent:
        return {"status": "consistent", "message": "Order financial data is consistent"}

    raise HTTPException(
        status_code=status.HTTP_409_CONFLICT,
        detail="Desynchronization detected between cached status and ledger calculation",
    )

# endregion
