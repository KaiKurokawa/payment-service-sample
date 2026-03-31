"""
Shared Logging Utilities.

This module defines the core logging setup and contextual logging
utilities used across the entire project. It provides structured,
stage-aware, and context-rich logging for both business and
technical layers.

Exports:
    - setup_logging:
        Initializes logging configuration with optional JSON formatting.

    - add_local_context, replace_local_context:
        Adds or replaces short-lived context for a single log-producing
        operation (e.g. inside a function, method, or `log_stage` block).

    - add_bound_context, replace_bound_context:
        Adds or replaces temporary thread-local context that persists across
        multiple nested calls or decorators during a single logical operation.
        Despite the name, this context is not permanent or global — it must be
        explicitly cleared after use.

    - with_log_context:
        Decorator that injects contextual information for the duration of a function.

    - log_stage:
        Context manager for logging execution stages, supporting automatic
        duration tracking and structured stage metadata.

Contextual Logging Strategy:
    - Local Context (Temporary):
        Ephemeral and scoped to a single function or code block.
        Should be used with the `with` statement.
        Automatically cleared when the block exits.

    - Bound Context (Thread-local, Temporary):
        Lives across multiple function calls within a single logical operation
        (e.g. a task or orchestrator run). Also intended for use with `with`.
        Must be explicitly cleared or replaced to avoid leakage.

Note:
    All contextual logging functions provide temporary context.
    They must be used via `with`, or as decorators (e.g. `@with_log_context`),
    to ensure predictable lifespan and avoid accidental persistence.
"""

from .setup import setup_logging

# Local (per-block) logging context — must be used with `with`
from .context import (
    add_local_context,
    log_stage,
    replace_local_context,
    with_log_context,
)

# Thread-local (call-chain) logging context — also temporary
from .context import (
    add_bound_context,
    replace_bound_context,
)
