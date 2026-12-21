"""Collects screenshot / video / trace / log when a UI test fails."""
from pathlib import Path
from typing import Optional

import allure
from playwright.sync_api import BrowserContext, Page, Video

from Utils.Logs.logger import get_logger, log_file_path
from Utils.Reports import allure_helpers

logger = get_logger(__name__)


def _safe_name(name: str) -> str:
    return "".join(character if character.isalnum() or character in "-_" else "_" for character in name)


def capture_page(page: Optional[Page], test_name: str, screenshots_dir: Path) -> None:
    """Full-page screenshot plus the rendered HTML."""
    if page is None or page.is_closed():
        return
    safe = _safe_name(test_name)
    try:
        screenshots_dir.mkdir(parents=True, exist_ok=True)
        screenshot_path = screenshots_dir / f"{safe}.png"
        page.screenshot(path=str(screenshot_path), full_page=True)
        allure_helpers.attach_png(screenshot_path.read_bytes(), f"screenshot_{safe}")
        logger.info("Screenshot saved to %s", screenshot_path)
    except Exception as error:  # noqa: BLE001 - never let artifact collection fail a test
        logger.warning("Could not capture screenshot: %s", error)

    try:
        allure_helpers.attach_html(page.content(), f"page_html_{safe}")
    except Exception as error:  # noqa: BLE001
        logger.warning("Could not capture page HTML: %s", error)


def capture_trace(
    context: Optional[BrowserContext], test_name: str, traces_dir: Path, failed: bool
) -> None:
    """Stop tracing, keeping the zip only when the test failed.

    Tracing must be stopped either way, otherwise the context closes with the
    recording still running.
    """
    if context is None:
        return
    safe = _safe_name(test_name)
    trace_path = traces_dir / f"{safe}.zip"
    try:
        if failed:
            traces_dir.mkdir(parents=True, exist_ok=True)
            context.tracing.stop(path=str(trace_path))
        else:
            context.tracing.stop()
    except Exception as error:  # noqa: BLE001
        logger.warning("Could not stop tracing: %s", error)
        return
    if failed and trace_path.exists():
        allure_helpers.attach_file(trace_path, f"trace_{safe}.zip")
        logger.info("Trace saved to %s", trace_path)


def capture_video(video: Optional[Video], test_name: str) -> None:
    """Attach the recording. Must be called after the page is closed, because
    Playwright only finalises the file at that point."""
    if video is None:
        return
    try:
        allure_helpers.attach_file(
            Path(video.path()),
            f"video_{_safe_name(test_name)}.webm",
            allure.attachment_type.WEBM,
        )
    except Exception as error:  # noqa: BLE001
        logger.warning("Could not attach video: %s", error)


def capture_log(test_name: str, tail_lines: int = 200) -> None:
    """Attach the tail of this worker's log file."""
    path = log_file_path()
    if not path.exists():
        return
    try:
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
        allure_helpers.attach_text("\n".join(lines[-tail_lines:]), f"log_{_safe_name(test_name)}")
    except Exception as error:  # noqa: BLE001
        logger.warning("Could not attach log: %s", error)