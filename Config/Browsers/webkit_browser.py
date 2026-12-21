from typing import Any, Dict

from Config.Browsers.browser import Browser


class WebkitBrowser(Browser):
    """WebKit engine (Safari-like). Channels do not apply here."""

    @property
    def name(self) -> str:
        return "webkit"

    @property
    def _browser_type(self):
        return self._playwright.webkit

    def _launch_arguments(self) -> Dict[str, Any]:
        arguments = super()._launch_arguments()
        arguments.pop("channel", None)
        return arguments