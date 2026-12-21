"""Shared behaviour for every page object."""
from typing import Optional
from urllib.parse import urlparse

import allure
from playwright.sync_api import Locator, Page

from Utils.Logs.logger import get_logger

logger = get_logger(__name__)


class BasePage:
    #: Path appended to base_url, e.g. "/auth/login".
    URL_PATH: str = "/"

    #: data-test attribute that proves the page finished rendering.
    LOADED_MARKER: str = ""

    def __init__(self, page: Page):
        self.page = page

    def by_test(self, value: str) -> Locator:
        return self.page.locator(f"[data-test='{value}']")

    def open(self, path: Optional[str] = None) -> "BasePage":
        target = path if path is not None else self.URL_PATH
        # Opened by hand: @allure.step only formats declared arguments, so a
        # title referring to self raises KeyError.
        with allure.step(f"Open {target}"):
            logger.info("Navigating to %s", target)
            self.page.goto(target, wait_until="domcontentloaded")
            return self.wait_until_loaded()

    def wait_until_loaded(self) -> "BasePage":
        if self.LOADED_MARKER:
            self.by_test(self.LOADED_MARKER).first.wait_for(state="visible")
        return self

    @property
    def url(self) -> str:
        return self.page.url

    @property
    def path(self) -> str:
        """The URL without scheme and host, which is what tests assert on."""
        parsed = urlparse(self.page.url)
        return parsed.path + (f"?{parsed.query}" if parsed.query else "")