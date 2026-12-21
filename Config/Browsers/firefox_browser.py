from typing import Any, Dict

from Config.Browsers.browser import Browser


class FirefoxBrowser(Browser):
    """Firefox engine. Channels do not apply here."""

    @property
    def name(self) -> str:
        return "firefox"

    @property
    def _browser_type(self):
        return self._playwright.firefox

    def _launch_arguments(self) -> Dict[str, Any]:
        arguments = super()._launch_arguments()
        arguments.pop("channel", None)
        return arguments