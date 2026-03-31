"""
Payment API endpoints for retrieving and managing individual payment lifecycles.

Handles mapping from domain Result models to API Response models with safe conversions.
"""

import json
from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends, Header, status

# Use case classes (type hints)
from .....application.use_cases.commands.refund_payment import RefundPayment
from .....application.use_cases.commands.sync_payment_status import (
    SyncPaymentStatus,
)
from .....application.use_cases.queries.get_payment import GetPayment
from .....application.use_cases.queries.get_payment_history import (
    GetPaymentHistory,
)

# Domain values
from .....domain.results import PaymentResult, PaymentStatusLogResult

# Dependency providers
from .....infrastructure.dependencies import (
    get_payment_history_use_case,
    get_payment_use_case,
    get_refund_payment_use_case,
    get_sync_payment_status_use_case,
)

# Request / Response schemas
from ..schemas.requests import RefundPaymentRequest
from ..schemas.responses import PaymentResponse, PaymentStatusResponse

router = APIRouter(prefix="/payments", tags=["payments"])


# region Helpers

# region Private mappers

def _map_payment_result_to_response(result: PaymentResult) -> PaymentResponse:
    """
    Safely map domain PaymentResult to API PaymentResponse.
    """

    # Handle external_metadata: convert string to dict if needed
    external_metadata = result.external_metadata

    if isinstance(external_metadata, str):
        try:
            external_metadata = json.loads(external_metadata)
        except (json.JSONDecodeError, TypeError):
            external_metadata = {}

    # Handle created_at with safe default
    created_at = result.created_at if hasattr(result, 'created_at') and result.created_at else datetime.utcnow()

    return PaymentResponse(
        id=UUID(result.id),
        order_id=UUID(result.order_id),
        method=result.method,
        external_metadata=external_metadata,
        created_at=created_at,
    )


def _map_payment_status_log_result_to_response(
    result: PaymentStatusLogResult
) -> PaymentStatusResponse:
    """
    Map domain PaymentStatusLogResult to API PaymentStatusResponse.
    """

    return PaymentStatusResponse(
        id=getattr(result, 'id', 0),                    # fallback if no id
        payment_id=result.payment_id,
        status=result.status,
        change_source=result.change_source,
        raw_payload=result.raw_payload,
        recorded_at=result.recorded_at,
    )

# endregion

# endregion


# region Routes

# region Direct Access

@router.get("/{payment_id}", response_model=PaymentResponse)
async def get_payment(
    payment_id: UUID,
    use_case: GetPayment = Depends(get_payment_use_case),
) -> PaymentResponse:
    """
    Retrieve payment passport including external_metadata.
    """

    result: PaymentResult | None = await use_case(payment_id)

    if not result:
        raise HTTPException(status_code=404, detail="Payment not found")

    return _map_payment_result_to_response(result)


@router.get("/{payment_id}/history", response_model=list[PaymentStatusResponse])
async def get_payment_history(
    payment_id: UUID,
    use_case: GetPaymentHistory = Depends(get_payment_history_use_case),
) -> list[PaymentStatusResponse]:
    """
    Retrieve full chronological history of status changes.
    """

    results: list[PaymentStatusLogResult] = await use_case(payment_id)
    return [_map_payment_status_log_result_to_response(r) for r in results]


# endregion

# region Commands

@router.post(
    "/{payment_id}/sync",
    response_model=PaymentResponse,
    status_code=status.HTTP_200_OK,
)
async def sync_payment_status(
    payment_id: UUID,
    use_case: SyncPaymentStatus = Depends(get_sync_payment_status_use_case),
) -> PaymentResponse:
    """
    Force synchronization with external acquiring system.
    """

    result: PaymentResult = await use_case(payment_id)
    return _map_payment_result_to_response(result)


@router.post(
    "/{payment_id}/refund",
    response_model=PaymentResponse,
    status_code=status.HTTP_200_OK,
)
async def refund_payment(
    payment_id: UUID,
    request: RefundPaymentRequest,
    x_idempotency_key: UUID = Header(..., alias="X-Idempotency-Key"),
    use_case: RefundPayment = Depends(get_refund_payment_use_case),
) -> PaymentResponse:
    """
    Initiate a refund for the payment.
    """

    result: PaymentResult = await use_case(
        payment_id, request, idempotency_key=x_idempotency_key
    )

    return _map_payment_result_to_response(result)

# endregion

# endregion
