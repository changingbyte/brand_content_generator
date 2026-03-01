"""
Logging configuration for Brand Content Generator.

Centralized setup for console and optional file logging.
Use LOG_LEVEL (DEBUG|INFO|WARNING|ERROR) and LOG_FILE (path) in the environment to override.
"""

import logging
import os
import sys
from typing import Optional


_DEFAULT_FORMAT = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
_DEFAULT_DATE = "%Y-%m-%d %H:%M:%S"


def setup_logging(
    level: Optional[str] = None,
    log_file: Optional[str] = None,
    format_string: Optional[str] = None,
) -> None:
    """
    Configure root logger with console and optional file output.

    Args:
        level: Log level (DEBUG, INFO, WARNING, ERROR). Default: from LOG_LEVEL env or INFO.
        log_file: Optional path to log file. Default: from LOG_FILE env.
        format_string: Log format. Default: timestamp | level | name | message.
    """
    level = level or os.getenv("LOG_LEVEL", "INFO").upper()
    log_file = log_file or os.getenv("LOG_FILE") or None
    format_string = format_string or _DEFAULT_FORMAT

    numeric = getattr(logging, level, logging.INFO)
    if not isinstance(numeric, int):
        numeric = logging.INFO

    root = logging.getLogger()
    root.setLevel(numeric)

    # Avoid duplicate handlers on reload
    root.handlers.clear()

    formatter = logging.Formatter(format_string, datefmt=_DEFAULT_DATE)

    # Console
    sh = logging.StreamHandler(sys.stdout)
    sh.setLevel(numeric)
    sh.setFormatter(formatter)
    root.addHandler(sh)

    # Optional file
    if log_file:
        try:
            fh = logging.FileHandler(log_file, encoding="utf-8")
            fh.setLevel(numeric)
            fh.setFormatter(formatter)
            root.addHandler(fh)
        except OSError as e:
            root.warning("Could not open log file %s: %s", log_file, e)

    logging.getLogger(__name__).info(
        "Logging configured: level=%s, file=%s", level, log_file or "none"
    )


def get_logger(name: str) -> logging.Logger:
    """Return a logger for the given module name. Prefer logging.getLogger(__name__) in modules."""
    return logging.getLogger(name)
