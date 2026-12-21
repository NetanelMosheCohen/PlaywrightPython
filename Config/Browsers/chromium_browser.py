from Config.Browsers.browser import Browser


class ChromiumBrowser(Browser):
    """Chromium engine. Locally it can run the bundled build or a branded
    channel such as msedge/chrome."""

    @property
    def name(self) -> str:
        return self._settings.browser_channel or "chromium"

    @property
    def _browser_type(self):
        return self._playwright.chromium