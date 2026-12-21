"""Central logging setup.

Every module calls ``get_logger(__name__)``. Handlers are attached once, to the
root "automation" logger, so xdist workers each get their own file and secrets are
masked before anything is written.
"""
import logging
import os
import re
import sys
from pathlib import Path

LOGS_DIR = Path(__file__).resolve().parent
ROOT_LOGGER_NAME = "automation"

_SECRET_PATTERNS = [
    re.compile(
        r"""(?ix)(["']?(?:password|access[_-]?token|refresh[_-]?token|authorization|api[_-]?key|client[_-]?secret)["']?\s*[:=]\s*)"""
        r"""(?:"[^"]*"|'[^']*'|bearer\s+[^\s,;&}]+|[^\s,;&}]+)"""
    ),
    re.compile(r"(Bearer\s+)[A-Za-z0-9\-._~+/]+=*", re.IGNORECASE),
]


class SecretMaskingFilter(logging.Filter):
    """Replaces credential values with *** in every log record."""

    def filter(self, record: logging.LogRecord) -> bool:
        message = record.getMessage()
        masked = message
        for pattern in _SECRET_PATTERNS:
            masked = pattern.sub(
                lambda match: match.group(1) + '"***"',
                masked,
            )
        if masked != message:
            record.msg = masked
            record.args = ()
        return True


def _worker_suffix() -> str:
    """xdist sets PYTEST_XDIST_WORKER (gw0, gw1 ...). Serial runs get 'main'."""
    return os.environ.get("PYTEST_XDIST_WORKER", "main")


def configure_logging(level: str = "INFO") -> None:
    """Attach the console and per-worker file handlers exactly once."""
    root = logging.getLogger(ROOT_LOGGER_NAME)
    if root.handlers:
        root.setLevel(level)
        return

    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    root.setLevel(level)
    root.propagate = False

    formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-7s | %(worker)s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    secret_filter = SecretMaskingFilter()
    worker = _worker_suffix()

    class _WorkerAdapterFilter(logging.Filter):
        def filter(self, record: logging.LogRecord) -> bool:
            record.worker = worker
            return True

    file_handler = logging.FileHandler(LOGS_DIR / f"automation_{worker}.log", encoding="utf-8")
    file_handler.setFormatter(formatter)
    file_handler.addFilter(_WorkerAdapterFilter())
    file_handler.addFilter(secret_filter)

    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)
    console_handler.addFilter(_WorkerAdapterFilter())
    console_handler.addFilter(secret_filter)

    root.addHandler(file_handler)
    root.addHandler(console_handler)


def get_logger(name: str) -> logging.Logger:
    """Child logger of the framework root logger."""
    short_name = name.split(".")[-1]
    return logging.getLogger(f"{ROOT_LOGGER_NAME}.{short_name}")


def log_file_path() -> Path:
    return LOGS_DIR / f"automation_{_worker_suffix()}.log"