"""Abstract browser launcher. Concrete subclasses only choose the engine."""
from abc import ABC, abstractmethod
from typing import TYPE_CHECKING, Any, Dict

from playwright.sync_api import Browser as PlaywrightBrowser
from playwright.sync_api import BrowserContext, Playwright

from Utils.Logs.logger import get_logger

if TYPE_CHECKING:
    from Config.settings import Settings

logger = get_logger(__name__)


class Browser(ABC):
    """Wraps launching an engine and creating isolated contexts from it."""

    def __init__(self, playwright: Playwright, settings: "Settings"):
        self._playwright = playwright
        self._settings = settings

    @property
    @abstractmethod
    def name(self) -> str:
        """Engine name as reported in the Allure environment."""

    @property
    @abstractmethod
    def _browser_type(self):
        """The Playwright BrowserType backing this engine."""

    def _launch_arguments(self) -> Dict[str, Any]:
        arguments: Dict[str, Any] = {
            "headless": self._settings.headless,
            "slow_mo": self._settings.slow_mo,
        }
        if self._settings.browser_channel:
            arguments["channel"] = self._settings.browser_channel
        return arguments

    def launch(self) -> PlaywrightBrowser:
        arguments = self._launch_arguments()
        logger.info("Launching %s with %s", self.name, arguments)
        return self._browser_type.launch(**arguments)

    def new_context(self, browser: PlaywrightBrowser) -> BrowserContext:
        """A fresh context per test, which is what keeps parallel runs isolated."""
        settings = self._settings
        context = browser.new_context(
            base_url=settings.base_url,
            viewport={"width": settings.viewport.width, "height": settings.viewport.height},
            locale=settings.locale,
            timezone_id=settings.timezone,
            ignore_https_errors=settings.ignore_https_errors,
            record_video_dir=str(settings.reports_dir / "videos") if settings.record_video else None,
        )
        context.set_default_timeout(settings.default_timeout)
        context.set_default_navigation_timeout(settings.navigation_timeout)
        return context