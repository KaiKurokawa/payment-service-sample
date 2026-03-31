"""
Structured contextual logging using ContextVars.

This module provides a flexible and structured logging context mechanism
based on Python's `contextvars`. It supports both permanent and temporary
logging context for local (function-level) and bound (application-wide) scopes.

The system enables consistent enrichment of log records with diagnostic and
business metadata (e.g., request_id, user_id, stage markers), while keeping
logging calls clean and declarative. It also includes special handling for
exceptions and stack traces, stage timing with `log_stage`, and a `with_log_context`
decorator for automatic context injection from function arguments.

Features:
    - Isolated context propagation across async tasks and threads
    - Automatic exception formatting and stack trace capture
    - Time-bound stage logging with duration measurement
    - Decorators for structured logging integration
    - Optional JSON formatter and logging filter integration

Typical Use Cases:
    - Distributed tracing (e.g., passing request/session/task identifiers)
    - Observability and diagnostics in async applications
    - Clean logging of stages and durations in ETL / processing pipelines

Usage:
    >>> from context_logging import with_log_context, log_stage
    >>> @with_log_context(user_id="uid")
    ... def process(uid): ...

    >>> with log_stage("data_import"):
    ...     run_import()
"""

import inspect
import json
import logging
import time
import traceback
from contextlib import contextmanager
from contextvars import ContextVar
from datetime import datetime
from typing import Any, Callable, ContextManager, Literal

__all__ = [
    "add_bound_context",
    "add_local_context",
    "log_stage",
    "replace_bound_context",
    "replace_local_context",
    "with_log_context"
]


# --- Context Variable Storage ---

# The bound context holds long-lived, cross-cutting identifiers (e.g., session_id).
_bound_context: ContextVar[dict[str, Any]] = ContextVar("_bound_context", default={})
# The local context holds temporary, function or stage-specific data.
_local_context: ContextVar[dict[str, Any]] = ContextVar("_local_context", default={})


# --- Special Field Handlers ---

def _handle_exception(fields: dict[str, Any]) -> None:
    """Formats an exception object into structured fields."""
    if "exception" in fields and isinstance(fields["exception"], BaseException):
        exception_object = fields.pop("exception")
        fields["exception_class"] = exception_object.__class__.__name__
        fields["exception_message"] = str(exception_object)
        fields["stack_trace"] = traceback.format_exc()

def _handle_stack_trace(fields: dict[str, Any]) -> None:
    """Adds a stack trace to the context if requested."""
    if fields.get("stack_trace") is True:
        # The slice [:-2] removes this handler's frame and its caller.
        fields["stack_trace"] = "".join(traceback.format_stack()[:-2])

# The handler registry. Easily extensible for future special keywords.
SPECIAL_HANDLERS: dict[str, Callable[[dict[str, Any]], None]] = {
    "exception": _handle_exception,
    "stack_trace": _handle_stack_trace,
}

def _process_fields(fields: dict[str, Any]) -> dict[str, Any]:
    """Processes a dictionary of fields, applying any special handlers."""
    processed_fields = fields.copy()
    for name, handler in SPECIAL_HANDLERS.items():
        if name in processed_fields:
            handler(processed_fields)
    return processed_fields


# --- Context Utilities ---

def get_log_context() -> dict[str, Any]:
    """
    Returns the current structured log context.

    Merges the bound and local contexts, with local context
    values overwriting bound ones in case of key collision.

    Returns:
        The complete current context.
    """

    bound_context = _bound_context.get()
    local_context = _local_context.get()
    return {**bound_context, **local_context}


# --- Core Local Context Functions ---

def add_local_context_permanent(**fields: Any) -> None:
    """Adds fields to the current local log context permanently."""
    current_context = _local_context.get().copy()
    processed_fields = _process_fields(fields)
    current_context.update(processed_fields)
    _local_context.set(current_context)


def replace_local_context_permanent(**fields: Any) -> None:
    """Replaces the current local log context permanently."""
    processed_fields = _process_fields(fields)
    _local_context.set(processed_fields)


@contextmanager
def add_local_context_temporary(**fields: Any) -> ContextManager[dict[str, Any]]:
    """Temporarily adds fields to the local log context."""
    processed_fields = _process_fields(fields)
    token = _local_context.set({**_local_context.get(), **processed_fields})
    try:
        yield processed_fields
    finally:
        _local_context.reset(token)


@contextmanager
def replace_local_context_temporary(**fields: Any) -> ContextManager[dict[str, Any]]:
    """Temporarily replaces the local log context."""
    processed_fields = _process_fields(fields)
    token = _local_context.set(processed_fields)
    try:
        yield processed_fields
    finally:
        _local_context.reset(token)


# --- Core Bound Context Functions ---

def add_bound_context_permanent(**fields: Any) -> None:
    """Adds fields to the current bound log context permanently."""
    current_context = _bound_context.get().copy()
    processed_fields = _process_fields(fields)
    current_context.update(processed_fields)
    _bound_context.set(current_context)


def replace_bound_context_permanent(**fields: Any) -> None:
    """Replaces the current bound log context permanently."""
    processed_fields = _process_fields(fields)
    _bound_context.set(processed_fields)


@contextmanager
def add_bound_context_temporary(**fields: Any) -> ContextManager[dict[str, Any]]:
    """Temporarily adds fields to the bound log context."""
    processed_fields = _process_fields(fields)
    token = _bound_context.set({**_bound_context.get(), **processed_fields})
    try:
        yield processed_fields
    finally:
        _bound_context.reset(token)


@contextmanager
def replace_bound_context_temporary(**fields: Any) -> ContextManager[dict[str, Any]]:
    """Temporarily replaces the bound log context."""
    processed_fields = _process_fields(fields)
    token = _bound_context.set(processed_fields)
    try:
        yield processed_fields
    finally:
        _bound_context.reset(token)


# --- Public API ---

add_local_context = add_local_context_temporary
replace_local_context = replace_local_context_temporary
add_bound_context = add_bound_context_temporary
replace_bound_context = replace_bound_context_temporary


@contextmanager
def log_stage(stage_name: str, **extra_fields: Any) -> ContextManager[dict[str, Any]]:
    """
    A context manager to automatically log the start, completion,
    and duration of a code block (stage).

    Arguments:
        stage_name:
            Name of the stage.
        **extra_fields:
            Additional key-value pairs to add to the local context
            for the duration of this stage.

    Yields:
        A dictionary to which summary data can be added.
        This data will be included in the final log message.

    Examples:
        >>> with log_stage("data_processing") as stage_data:
        ...     # Some work...
        ...     stage_data["items_processed"] = 100
    """

    logger = logging.getLogger()
    start_time = time.monotonic()
    summary_data = {}
    stage_context = {"stage": stage_name, **extra_fields}

    with add_local_context(**stage_context):
        logger.info("Stage starting.")
        try:
            yield summary_data
        except Exception:
            duration = time.monotonic() - start_time
            summary_data["duration_seconds"] = round(duration, 4)
            with add_local_context(**summary_data):
                 logger.error("Stage failed.")
            raise
        else:
            duration = time.monotonic() - start_time
            summary_data["duration_seconds"] = round(duration, 4)
            with add_local_context(**summary_data):
                logger.info("Stage completed.")


def with_log_context(*argument_names: str, **resolve_map: str) -> Callable:
    """
    Decorator to create a fresh local context for a function,
    populated with its arguments.

    The bound context is preserved.

    Arguments:
        *argument_names:
            Names of arguments to log with the same key.
        **resolve_map:
            Maps a new context key to a function argument's name.
            Example: `request_id="req_id"` logs the value of
            argument `req_id` under the key `request_id`.
    """

    def decorator(function: Callable) -> Callable:
        signature = inspect.signature(function)
        argument_map = {name: name for name in argument_names}
        argument_map.update({resolved_name: name for resolved_name, name in resolve_map.items()})

        if inspect.iscoroutinefunction(function):
            async def async_wrapper(*arguments, **keywords):
                bound_arguments = signature.bind(*arguments, **keywords)
                bound_arguments.apply_defaults()
                fields = {
                    resolved_name: bound_arguments.arguments.get(name)
                    for resolved_name, name in argument_map.items()
                }
                with replace_local_context(**fields):
                    return await function(*arguments, **keywords)
            return async_wrapper

        else:
            def sync_wrapper(*arguments, **keywords):
                bound_arguments = signature.bind(*arguments, **keywords)
                bound_arguments.apply_defaults()
                fields = {
                    resolved_name: bound_arguments.arguments.get(name)
                    for resolved_name, name in argument_map.items()
                }
                with replace_local_context(**fields):
                    return function(*arguments, **keywords)
            return sync_wrapper

    return decorator


# --- Logging Integration Utilities ---

class ContextFilter(logging.Filter):
    """A logging filter that injects the current log context
    into each LogRecord."""
    def __init__(self, name: str = "", context_key: str = "log_context"):
        super().__init__(name)
        self.context_key = context_key

    def filter(self, record: logging.LogRecord) -> bool:
        """Attaches the context from get_log_context() to the LogRecord."""
        setattr(record, self.context_key, get_log_context())
        return True


class ContextJSONFormatter(logging.Formatter):
    """A logging formatter that outputs log records as JSON strings,
    automatically including the structured log context."""
    def __init__(
        self,
        message_format: str | None = None,
        date_format: str | None = None,
        style: Literal["%", "{", "$"] = "%",
        context_key: str = "log_context"
    ):
        super().__init__(message_format, date_format, style)
        self.context_key = context_key

    def format(self, record: logging.LogRecord) -> str:
        """Formats a LogRecord into a JSON string."""
        log_data = {
            "date": datetime.fromtimestamp(record.created).isoformat(),
            "level": record.levelname,
            "message": record.getMessage(),
            "logger": record.name,
            "module": record.module,
            "function": record.funcName,
            "line_number": record.lineno,
            "file": record.pathname,
        }

        # Merge the structured context if it exists on the record.
        if hasattr(record, self.context_key):
            context = getattr(record, self.context_key)
            if isinstance(context, dict):
                log_data.update(context)

        # Add exception info if present.
        if record.exc_info:
            log_data["exception_details"] = self.formatException(record.exc_info)

        return json.dumps(log_data, ensure_ascii=False)
