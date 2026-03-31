"""
Main entry point for the Payment Core Demo Service.

Responsibilities:
- Creates the FastAPI application instance
- Configures CORS middleware
- Includes top-level API routes
- Implements a basic health check endpoint
- Uses Lifespan events for startup/shutdown handling
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .infrastructure.settings import settings
from .presentation.api import router as api_router


# Lifespan context (startup/shutdown)
@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifespan context.

    Place startup and shutdown logic here:
    - Startup: initialize DB connections, clients, caches
    - Shutdown: cleanup resources, close connections
    """

    # Startup logic
    # Example: await init_db_pool()
    yield

    # Shutdown logic
    # Example: await close_db_pool()


# FastAPI Application Instance
application = FastAPI(
    title="Payment Core Demo Service",
    version="1.0.0",
    description="Immutable Ledger Payment Demo Service",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    lifespan=lifespan,  # attach lifespan context

    openapi_tags=[
        {"name": "orders", "description": "Order financial state and balances"},
        {"name": "payments", "description": "Payment lifecycle and acquiring operations"},
    ],
)


# CORS Middleware
application.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Include API Routers
application.include_router(api_router)


# Root Health Check Endpoint
@application.get("/", tags=["health"], summary="Service health check")
async def health_check():
    """
    Basic endpoint to verify the service is running.

    Returns:
        dict: Current status, service name, and environment.
    """

    return {
        "status": "healthy",
        "service": "payment-core-demo",
        "environment": settings.APP_ENV,
    }
