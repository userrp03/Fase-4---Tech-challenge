"""Structured logging (structlog) with automatic redaction of secrets."""

from __future__ import annotations

import logging
from collections.abc import MutableMapping
from typing import Any

import structlog
from structlog.typing import FilteringBoundLogger, Processor

# A field is sensitive when its name is one of these, or ends with "_<one of these>".
# Matching on whole name parts (not substrings) keeps fields such as "keypoints" readable.
_SENSITIVE_NAMES = ("key", "secret", "token", "password", "authorization")


def _is_sensitive(name: str) -> bool:
    lowered = name.lower()
    return any(lowered == part or lowered.endswith(f"_{part}") for part in _SENSITIVE_NAMES)


def redact_sensitive(
    _logger: object,
    _method_name: str,
    event_dict: MutableMapping[str, Any],
) -> MutableMapping[str, Any]:
    """structlog processor: mask the value of every sensitive top-level field."""
    for name in event_dict:
        if _is_sensitive(name):
            event_dict[name] = "***"
    return event_dict


def configure_logging(level: str = "INFO", *, json_output: bool = False) -> None:
    """Configure process-wide logging. JSON output is meant for production."""
    renderer: Processor = (
        structlog.processors.JSONRenderer()
        if json_output
        else structlog.dev.ConsoleRenderer(colors=False)
    )
    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso", utc=True),
            redact_sensitive,
            renderer,
        ],
        wrapper_class=structlog.make_filtering_bound_logger(
            logging.getLevelNamesMapping()[level.upper()]
        ),
        logger_factory=structlog.PrintLoggerFactory(),
        cache_logger_on_first_use=False,
    )


def get_logger(name: str | None = None) -> FilteringBoundLogger:
    """Return a bound logger; pass ``__name__`` to tag the emitting module."""
    logger: FilteringBoundLogger = structlog.get_logger(name)
    return logger
