"""Allure attachment and environment helpers."""
import json
from pathlib import Path
from typing import Any

import allure

from Utils.Logs.logger import get_logger

logger = get_logger(__name__)


def attach_text(body: str, name: str) -> None:
    allure.attach(body, name=name, attachment_type=allure.attachment_type.TEXT)


def attach_json(body: Any, name: str) -> None:
    try:
        payload = body if isinstance(body, str) else json.dumps(body, indent=2, ensure_ascii=False)
    except (TypeError, ValueError):
        payload = str(body)
    allure.attach(payload, name=name, attachment_type=allure.attachment_type.JSON)


def attach_png(body: bytes, name: str) -> None:
    allure.attach(body, name=name, attachment_type=allure.attachment_type.PNG)


def attach_html(body: str, name: str) -> None:
    allure.attach(body, name=name, attachment_type=allure.attachment_type.HTML)


def attach_file(path: Path, name: str, attachment_type=None) -> None:
    """Attach a file from disk, skipping silently when it was never produced."""
    if not path or not Path(path).exists():
        logger.debug("Nothing to attach, file missing: %s", path)
        return
    allure.attach.file(str(path), name=name, attachment_type=attachment_type)


def write_environment(results_dir: Path, values: dict) -> None:
    """Create allure environment.properties so the report shows the run context."""
    results_dir.mkdir(parents=True, exist_ok=True)
    lines = [f"{key}={value}" for key, value in values.items() if value is not None]
    (results_dir / "environment.properties").write_text("\n".join(lines), encoding="utf-8")


def write_categories(results_dir: Path) -> None:
    """Classify failures in the report: product bug vs test bug vs infrastructure."""
    categories = [
        {
            "name": "Product defects",
            "matchedStatuses": ["failed"],
            "messageRegex": ".*AssertionError.*",
        },
        {
            "name": "Timeouts / flakiness",
            "matchedStatuses": ["broken", "failed"],
            "messageRegex": ".*(Timeout|TimeoutError).*",
        },
        {
            "name": "Infrastructure problems",
            "matchedStatuses": ["broken"],
            "messageRegex": ".*(ConnectionError|socket disconnected|certificate|ECONNRESET).*",
        },
        {
            "name": "Test defects",
            "matchedStatuses": ["broken"],
        },
    ]
    results_dir.mkdir(parents=True, exist_ok=True)
    (results_dir / "categories.json").write_text(
        json.dumps(categories, indent=2), encoding="utf-8"
    )

