"""
Structured logging configuration using structlog and stdlib.

This module provides a flexible and environment-aware logging setup built
on top of Python's standard logging and structlog. It supports console and
file logging with optional rotation, structured context injection, and
asynchronous compatibility.

Designed for modular integration across applications with minimal setup.

Usage:
    >>> from logging_setup import setup_logging
    >>> setup_logging(environment="development")
    >>> log = structlog.get_logger(__name__)
    >>> log.info("Logging is ready", example=True)
"""

import logging
import sys
from logging.handlers import RotatingFileHandler, TimedRotatingFileHandler
from pathlib import Path
from typing import Callable, Literal

import structlog
from structlog.types import EventDict, Processor

__all__ = ["setup_logging"]


def _create_location_processor(
    logger: logging.Logger, method_name: str, event_dict: EventDict
) -> EventDict:
    """
    Return a new event dictionary enriched with source location details.

    Adds function name, module name, line number, and filename of the original
    log call site into the structured log event dictionary.

    Arguments:
        logger:
            Standard library logger instance.
        method_name:
            Name of the logging method (e.g., "info", "error").
        event_dict:
            The event dictionary to enrich.

    Returns:
        The enriched event dictionary including source location info.
    """

    frame = logging.currentframe()
    if frame is not None:
        caller = frame.f_back.f_back  # Backtrack to the original log call.
        if caller is not None:
            enriched = event_dict.copy()
            enriched["function"] = caller.f_code.co_name
            enriched["module"] = caller.f_globals.get("__name__")
            enriched["line"] = caller.f_lineno
            enriched["file"] = caller.f_code.co_filename
            return enriched
    return event_dict


def _create_context_processor(
    custom_context_getter: Callable[[], dict[str, object]]
) -> Processor:
    """
    Create a structlog processor that adds custom context into logs.

    Arguments:
        custom_context_getter:
            Callable returning a dict of additional log context.

    Returns:
        A structlog processor function that updates the event dictionary.
    """

    def processor(
        logger: logging.Logger, method_name: str, event_dict: EventDict
    ) -> EventDict:
            try:
                return {**event_dict, **custom_context_getter()}
            except Exception as exc:
                return {**event_dict, "custom_context_error": str(exc)}

    return processor


def _create_base_processors() -> list[Processor]:
    """
    Return the base list of structlog processors without custom or location processors.

    Returns:
        List of standard structlog processor functions.
    """

    # Processors are functions that enrich and format a log record.
    # Their order is significant.
    return [
        structlog.contextvars.merge_contextvars,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.TimeStamper(fmt="iso", utc=True),
        structlog.processors.dict_tracebacks,
        structlog.processors.format_exc_info,
        structlog.processors.StackInfoRenderer(),
    ]


def _create_formatter(
    processors: list[Processor], environment: Literal["development", "production"]
) -> logging.Formatter:
    """
    Create a ProcessorFormatter with environment-specific rendering.

    Arguments:
        processors:
            List of structlog processors to run before rendering.
        environment:
            'development' for colored console logs, 'production' for JSON.

    Returns:
        A configured structlog ProcessorFormatter instance.
    """

    if environment == "development":
        # For development, use a colored console renderer if in a TTY.
        use_colors = sys.stdout.isatty()
        renderer = structlog.dev.ConsoleRenderer(colors=use_colors)
    else:
        # For production, use a clean JSON renderer.
        renderer = structlog.processors.JSONRenderer(sort_keys=True)

    return structlog.stdlib.ProcessorFormatter(
        foreign_pre_chain=processors,
        processor=renderer,
    )


def _create_console_handler(
    formatter: logging.Formatter, level: int
) -> logging.Handler:
    """
    Create and configure a console logging handler.

    Arguments:
        formatter:
            Formatter instance to format log records.
        level:
            Minimum log level for this handler.

    Returns:
        Configured StreamHandler for stdout.
    """

    handler = logging.StreamHandler(sys.stdout)
    handler.setLevel(level)
    handler.setFormatter(formatter)
    return handler


def _create_file_handler(
    log_path: Path | str | None,
    formatter: logging.Formatter,
    file_level: int,
    rotation_type: Literal["size", "time", None],
    rotation_when: str,
    file_size_limit: int,
    backup_count: int,
) -> logging.Handler | None:
    """
    Create a file logging handler with optional rotation.

    Arguments:
        log_path:
            Path to the log file.
        formatter:
            Formatter instance to format log records.
        file_level:
            Minimum log level for this handler.
        rotation_type:
            Rotation strategy ('size', 'time', or None).
        rotation_when:
            Interval for time-based rotation (e.g., 'midnight', 'h').
        file_size_limit:
            Maximum file size in mebibytes for size-based rotation.
        backup_count:
            Number of rotated log files to keep.

    Returns:
        Configured file logging handler or None if creation fails.
    """

    if not log_path:
        return None

    try:
        resolved_path = Path(log_path).resolve()
        resolved_path.parent.mkdir(parents=True, exist_ok=True)

        match rotation_type:
            case "size":
                handler = RotatingFileHandler(
                    resolved_path,
                    maxBytes=file_size_limit * (1024 * 1024),
                    backupCount=backup_count,
                    encoding="utf-8",
                )
            case "time":
                handler = TimedRotatingFileHandler(
                    resolved_path,
                    when=rotation_when,
                    backupCount=backup_count,
                    encoding="utf-8",
                )
            case None | _:
                handler = logging.FileHandler(resolved_path, encoding="utf-8")

        handler.setLevel(file_level)
        handler.setFormatter(formatter)
        return handler

    except (PermissionError, OSError) as exception:
        # If the file logger fails, log a warning to the console and continue.
        print(
            f"Warning: Could not create log file at: '{log_path}'\n"
            f"Error: {exception}", file=sys.stderr
        )


def _normalize_log_level(level: int | str) -> int:
    """
    Normalize log level input to integer log level.

    Arguments:
        level:
            Log level as integer or case-insensitive string.

    Returns:
        Log level as integer.

    Raises:
        ValueError: If the level is invalid.
    """

    match level:
        case str():
            numeric_level = logging.getLevelName(level.upper())
            if not isinstance(numeric_level, int):
                raise ValueError(f"Invalid log level string: {level}")
            return numeric_level
        case int():
            return level
        case _:
            raise ValueError(f"Invalid log level type: {level}")


def setup_logging(
    environment: Literal["development", "production"] = "development",
    log_path: Path | str | None = None,
    async_mode: bool = True,
    custom_context_getter: Callable[[], dict[str, object]] | None = None,

    console_level: int | str = "info",
    file_level: int | str = "debug",

    rotation_type: Literal["size", "time", None] = "size",
    rotation_when: str = "midnight",
    file_size_limit: int = 5,
    backup_count: int = 3,
) -> None:
    """
    Configures application-wide logging using structlog.

    This function establishes a logging pipeline that adapts to the execution
    environment. In 'development', logs are human-readable and colored. In
    'production', they are structured as JSON for machine parsing.

    Supports both standalone usage and integration with structured context
    systems such as `log_context`.

    Notes:
        When `async_mode` is True, this logger is intended for use
        within an application running an event loop (e.g., asyncio). Graceful
        shutdown should be handled by the application framework.

    Arguments:
        environment:
            Operational environment: 'development' (console) or 'production' (JSON).
        log_path:
            Optional path to write file logs.
        async_mode:
            Whether to use asynchronous log processing.
        custom_context_getter:
            Optional callable to inject structured context.
        console_level:
            Minimum log level for console output.
        file_level:
            Minimum log level for file output.
        rotation_type:
            Rotation strategy ('size', 'time', or None).
        rotation_when:
            Interval for time-based rotation (e.g., 'midnight', 'h').
        file_size_limit:
            Maximum file size in mebibytes for size-based rotation.
        backup_count:
            Number of rotated log files to keep.

    Examples:
        - Basic setup for local development:
            >>> setup_logging(environment="development")
            >>> log = structlog.get_logger("my_app")
            >>> # Output will be a colored, human-readable line in the console.
            >>> log.info("User logged in", user_id=123)

        - Production setup with file logging and different levels:
            >>> setup_logging(
            ...     environment="production",
            ...     custom_context_getter=get_log_context,
            ...     console_level="info",
            ...     file_level="debug",
            ...     log_path="/var/log/my_app.log",
            ...     rotation_type="size"
            ... )
            >>> log = structlog.get_logger("my_service")
            >>> # This message will only be written to the log file.
            >>> log.debug("Connecting to database", db_host="prod-db")

        - Asynchronous setup within an asyncio application:
            >>> import asyncio
            >>> async def main():
            ...     # Configuration must be called inside the running event loop
            ...     # for async_mode=True to work correctly.
            ...     setup_logging(environment="production", async_mode=True)
            ...     log = structlog.get_logger()
            ...     await log.info("Async task completed.")
    """

    console_level = _normalize_log_level(console_level)
    file_level = _normalize_log_level(file_level)

    # Configure the root logger.
    root_logger = logging.getLogger()
    root_logger.handlers.clear()

    # Set the lowest level to not block messages before they reach a handler.
    root_logger.setLevel(min(console_level, file_level))

    processors = _create_base_processors()
    processors.append(_create_location_processor)

    if custom_context_getter:
        custom_processor = _create_context_processor(custom_context_getter)
        processors.insert(0, custom_processor)

    formatter = _create_formatter(processors, environment)
    handlers = [_create_console_handler(formatter, console_level)]

    if log_path:
        file_handler = _create_file_handler(
            log_path=log_path,
            formatter=formatter,
            file_level=file_level,
            rotation_type=rotation_type,
            rotation_when=rotation_when,
            file_size_limit=file_size_limit,
            backup_count=backup_count,
        )
        handlers.append(file_handler)

    for handler in handlers:
        root_logger.addHandler(handler)

    structlog.configure(
        processors=processors + [structlog.stdlib.ProcessorFormatter.wrap_for_formatter],
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=(
            structlog.stdlib.AsyncBoundLogger
                if async_mode
                else structlog.stdlib.BoundLogger
        ),
        cache_logger_on_first_use=True,
    )
