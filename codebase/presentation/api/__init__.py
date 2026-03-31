"""
Top-level API router.
Includes all versioned API routers under the /api prefix.
"""

from fastapi import APIRouter

from .v1 import router as v1_router

router = APIRouter(prefix="/api")

router.include_router(v1_router)
