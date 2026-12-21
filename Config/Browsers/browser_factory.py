"""Maps the configured engine to a Browser implementation."""
from typing import TYPE_CHECKING, Dict, Type

from playwright.sync_api import Playwright

from Config.Browsers.browser import Browser
from Config.Browsers.chromium_browser import ChromiumBrowser
from Config.Browsers.firefox_browser import FirefoxBrowser
from Config.Browsers.supported_browsers import SupportedBrowsers
from Config.Browsers.webkit_browser import WebkitBrowser

if TYPE_CHECKING:
    from Config.settings import Settings

#: Settings validates the enum, so an unknown name is rejected before this point.
#: A missing entry here would mean a new engine was added without a wrapper.
_BROWSERS: Dict[SupportedBrowsers, Type[Browser]] = {
    SupportedBrowsers.CHROMIUM: ChromiumBrowser,
    SupportedBrowsers.FIREFOX: FirefoxBrowser,
    SupportedBrowsers.WEBKIT: WebkitBrowser,
}


class BrowserFactory:
    @staticmethod
    def get_browser(playwright: Playwright, settings: "Settings") -> Browser:
        try:
            browser_class = _BROWSERS[settings.browser]
        except KeyError as error:
            raise NotImplementedError(
                f"{settings.browser.value} has no Browser implementation in {__name__}"
            ) from error
        return browser_class(playwright, settings)