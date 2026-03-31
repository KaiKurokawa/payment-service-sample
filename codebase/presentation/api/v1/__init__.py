"""
Version 1 API entry point.
Includes all v1 route modules under the /api/v1 prefix.
"""

from fastapi import APIRouter

from .routes import router as v1_routes

router = APIRouter(prefix="/v1")

router.include_router(v1_routes)
