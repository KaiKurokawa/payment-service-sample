"""
Asynchronous HTTP Engine for Robust and Configurable Requests.

This module exposes a high-level HTTP engine (`AsyncHTTPEngine`) designed
for resilient and transparent communication with external APIs.

Key Features:
- Built on `httpx`, supporting full async interface and HTTP2.
- Automatic retry mechanism with exponential backoff and jitter.
- Optional, safe caching via `hishel` (in-memory or file-based).
- Transparent proxy support (both global and per-request).
- Unified exception (`HTTPError`) for consistent error handling.
- Clean abstraction layer suitable for reuse in infrastructure services.

Usage:
    >>> from sources.common.http import AsyncHTTPEngine
    >>> async with AsyncHTTPEngine() as engine:
    ...     response = await engine.get("https://example.com")
    ...     print(response.json())
"""

from .async_http_engine import AsyncHTTPEngine, HTTPError
