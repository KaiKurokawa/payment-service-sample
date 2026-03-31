"""
A universal, robust, and asynchronous HTTP client based on httpx.

This module provides a high-level `AsyncHTTPEngine` for making HTTP
requests. It is designed for reliability and ease of use, incorporating
features like automatic retries, optional and safe caching, flexible proxy
support (both global and per-request), and fine-grained connection pool
management. The engine is self-contained and prioritizes clear intent and
predictable behavior, making it suitable for a wide range of applications.

Key Features:
-   Built on `httpx`, a modern and fully-featured HTTP client.
-   Optional and safely implemented caching (in-memory or file-based)
    that does not cache error responses.
-   Configurable retry mechanism for transient network or server errors.
-   Global proxy support with optional per-request override.
-   Programmatic cache management (e.g., clearing the cache).
-   Clear and informative `HTTPError` exception for all failed requests.
"""

import asyncio
import json
import logging
import random
from dataclasses import dataclass, field
from types import TracebackType
from typing import Any, Literal, Self, Type

import httpx
from hishel import AsyncCacheTransport, Controller, FileStorage, InMemoryStorage

__all__ = [
    "AsyncHTTPEngine",
    "HTTPError",
]


logger = logging.getLogger(__name__)


# --- Custom Exceptions for Clear Error Handling ---

class HTTPError(Exception):
    """Custom exception for all HTTP-related errors."""

    def __init__(
        self,
        message: str,
        *,
        request: httpx.Request,
        response: httpx.Response | None = None,
    ):
        self.request = request
        self.response = response
        status = response.status_code if response else "N/A"
        response_body = response.text if response else "No response body."
        super().__init__(
            f"{message}\n"
            f"Request: {request.method} {request.url}\n"
            f"Status: {status}\n"
            f"Response Body: {response_body[:200]}..."
        )


# --- Configuration DataClasses ---

@dataclass
class RetryOptions:
    """Configuration for the request retry mechanism."""
    attempts: int = 3
    statuses: set[int] = field(default_factory=lambda: {429, 500, 502, 503, 504})
    backoff_factor: float = 0.5
    max_delay: float = 30.0
    jitter: bool = True


@dataclass
class CacheOptions:
    """Configuration for the optional caching mechanism."""
    enabled: bool = False
    storage_backend: Literal["memory", "file"] = "memory"
    storage_path: str | None = None
    expire_after: int = 3600

    def __post_init__(self):
        if self.storage_backend == "file" and self.storage_path is None:
            raise ValueError("Value of `storage_path` must be provided for file-based caching.")


# --- Response Wrapper for Convenient Access ---

class ResponseWrapper:
    """A wrapper for `httpx.Response` to provide a consistent interface."""

    def __init__(self, response: httpx.Response):
        self._response = response

    @property
    def status_code(self) -> int:
        return self._response.status_code

    @property
    def is_success(self) -> bool:
        return self._response.is_success

    @property
    def from_cache(self) -> bool:
        return self._response.extensions.get("from_cache", False)

    @property
    def headers(self) -> httpx.Headers:
        return self._response.headers

    @property
    def url(self) -> httpx.URL:
        return self._response.url

    def json(self) -> dict[str, Any] | list[Any]:
        try:
            return self._response.json()
        except json.JSONDecodeError as exception:
            raise HTTPError(
                message=f"Failed to decode JSON response: {exception}",
                request=self._response.request,
                response=self._response,
            ) from exception

    @property
    def text(self) -> str:
        return self._response.text

    @property
    def content(self) -> bytes:
        return self._response.content

    def raise_for_status(self) -> None:
        try:
            self._response.raise_for_status()
        except httpx.HTTPStatusError as exception:
            raise HTTPError(
                message=f"Request failed with status: {exception.response.status_code}",
                request=exception.request,
                response=exception.response,
            ) from exception


# --- Custom Transport ---

class RetryTransport(httpx.AsyncHTTPTransport):
    """A custom `httpx` transport that implements a retry strategy."""

    def __init__(self, retry_options: RetryOptions, **transport_arguments):
        self.retry_options = retry_options
        super().__init__(**transport_arguments)

    async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
        last_exception: Exception | None = None
        for attempt in range(self.retry_options.attempts):
            try:
                if attempt > 0:
                    delay = self.retry_options.backoff_factor * (2 ** (attempt - 1))
                    if self.retry_options.jitter:
                        delay += random.uniform(0, delay * 0.5)

                    delay = min(delay, self.retry_options.max_delay)
                    logger.info(
                        "Request to %s failed (attempt %d/%d). Retrying in %.2f seconds. Error: %s: %s",
                        request.url, attempt, self.retry_options.attempts, delay,
                        type(last_exception).__name__, last_exception,
                    )
                    await asyncio.sleep(delay)

                response = await super().handle_async_request(request)
                if response.status_code not in self.retry_options.statuses:
                    return response

                response.raise_for_status()

            except httpx.RequestError as exception:
                last_exception = exception
                continue

            except httpx.HTTPStatusError as exception:
                last_exception = exception
                if exception.response.status_code in self.retry_options.statuses:
                    continue
                raise HTTPError(
                    message=f"Request failed with non-retryable status: {exception.response.status_code}",
                    request=exception.request,
                    response=exception.response,
                ) from exception

        raise HTTPError(
            message=f"Request failed after {self.retry_options.attempts} attempts due to {type(last_exception).__name__}.",
            request=request,
        ) from last_exception


class ProxyTransport(httpx.AsyncHTTPTransport):
    """
    Transport that applies a default proxy unless overridden per-request.

    Allows setting a global proxy, but supports per-request override via:
    >>> request.extensions["proxies"] = {"all://": "http://custom:port"}
    """

    def __init__(self, default_proxy_url: str, **transport_arguments):
        super().__init__(**transport_arguments)
        self.default_proxy_url = default_proxy_url

    async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
        if "proxies" not in request.extensions:
            request.extensions["proxies"] = {"all://": self.default_proxy_url}
        return await super().handle_async_request(request)


# --- Main Engine Class ---

class AsyncHTTPEngine:
    """
    A universal asynchronous HTTP engine with optional caching, retries,
    and support for both global and per-request proxy configuration.

    Examples:
        >>> async with AsyncHTTPEngine(proxies={"all://": "http://global-proxy:port"}) as engine:
        ...     response = await engine.get("https://example.com")

        >>> async with AsyncHTTPEngine() as engine:
        ...     response = await engine.get(
        ...         "https://example.com",
        ...         extensions={"proxies": {"all://": "http://override-proxy:port"}}
        ...     )
    """

    def __init__(
        self,
        base_headers: dict[str, str] | None = None,
        timeout: float = 30.0,
        retry_options: RetryOptions | None = None,
        cache_options: CacheOptions | None = None,
        proxies: dict[str, str] | None = None,
        connection_limit: int = 100,
        connection_limit_per_host: int = 10,
    ):
        self._cache_controller: Controller | None = None

        transport: httpx.AsyncBaseTransport = RetryTransport(retry_options or RetryOptions())

        if proxies and "all://" in proxies:
            proxy_url = proxies["all://"]
            transport = ProxyTransport(default_proxy_url=proxy_url, retries=transport)

        if cache_options and cache_options.enabled:
            if cache_options.storage_backend == "file":
                storage = FileStorage(database_path=cache_options.storage_path)
            else:
                storage = InMemoryStorage()

            self._cache_controller = Controller(
                cacheable_status_codes=(200, 203, 300, 301, 308),
                cache_storage=storage,
                ttl=cache_options.expire_after,
            )
            transport = AsyncCacheTransport(
                transport=transport, controller=self._cache_controller
            )

        default_headers = {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/120.0.0.0 Safari/537.36"
            )
        }
        if base_headers:
            default_headers.update(base_headers)

        logger.debug(
            "Initializing httpx client with limits: "
            "max_connections=%d, max_keepalive_connections=%d",
            connection_limit, connection_limit_per_host,
        )

        self._client = httpx.AsyncClient(
            headers=default_headers,
            timeout=timeout,
            transport=transport,
            limits=httpx.Limits(
                max_connections=connection_limit,
                max_keepalive_connections=connection_limit_per_host,
            ),
        )

    async def request(
        self,
        method: str,
        url: str,
        **request_parameters: Any,
    ) -> ResponseWrapper:
        """
        Executes an HTTP request.

        Supports per-request proxy override via `extensions={"proxies": {...}}`.

        Arguments:
            method:
                The HTTP method (e.g., 'GET', 'POST').
            url:
                The target URL for the request.
            request_parameters:
                Additional arguments passed to `httpx.AsyncClient.request`.

        Returns:
            A `ResponseWrapper` instance.
        """
        response = await self._client.request(method, url, **request_parameters)
        return ResponseWrapper(response)

    async def clear_cache(self) -> None:
        """
        Clears the cache storage if caching is enabled.

        If caching is not enabled, this method logs a warning and does nothing.
        """

        if self._cache_controller:
            await self._cache_controller.cache_storage.clear()
            logger.info("HTTP cache has been cleared.")
        else:
            logger.warning("Attempted to clear cache, but caching is not enabled.")

    async def get(self, url: str, **request_parameters: Any) -> ResponseWrapper:
        return await self.request("GET", url, **request_parameters)

    async def post(self, url: str, **request_parameters: Any) -> ResponseWrapper:
        return await self.request("POST", url, **request_parameters)

    async def put(self, url: str, **request_parameters: Any) -> ResponseWrapper:
        return await self.request("PUT", url, **request_parameters)

    async def delete(self, url: str, **request_parameters: Any) -> ResponseWrapper:
        return await self.request("DELETE", url, **request_parameters)

    async def patch(self, url: str, **request_parameters: Any) -> ResponseWrapper:
        return await self.request("PATCH", url, **request_parameters)

    async def aclose(self) -> None:
        if not self._client.is_closed:
            await self._client.aclose()
            logger.info("HTTP Engine client closed.")

    async def __aenter__(self) -> Self:
        return self

    async def __aexit__(
        self,
        exc_type: Type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        await self.aclose()
