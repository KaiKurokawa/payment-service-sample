"""
Version 1 API route registration.
Includes all versioned endpoints under the /api/v1 prefix.
"""

from fastapi import APIRouter

from .orders import router as orders_router
from .payments import router as payments_router

router = APIRouter()

router.include_router(orders_router)
router.include_router(payments_router)
