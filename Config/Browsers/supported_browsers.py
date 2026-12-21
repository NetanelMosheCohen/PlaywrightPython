from enum import Enum


class SupportedBrowsers(str, Enum):
    """Browser engines the framework knows how to launch."""

    CHROMIUM = "CHROMIUM"
    FIREFOX = "FIREFOX"
    WEBKIT = "WEBKIT"