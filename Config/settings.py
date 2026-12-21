"""Typed, validated settings.

Defaults live in Config/config.json; environment variables and CLI overrides take precedence.
"""
import json
import os
from pathlib import Path
from typing import Any, Dict, Optional

from dotenv import dotenv_values
from pydantic import BaseModel, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from Config.Browsers.supported_browsers import SupportedBrowsers

ROOT_DIR = Path(__file__).resolve().parent.parent
CONFIG_FILE = ROOT_DIR / "Config" / "config.json"


class Viewport(BaseModel):
    """Plain model: a nested BaseSettings would try to read its own env vars."""

    width: int
    height: int


class Settings(BaseSettings):
    """Validated settings schema; default values are supplied by config.json."""

    model_config = SettingsConfigDict(
        env_file=ROOT_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    test_env: str
    base_url: str
    api_url: str

    browser: SupportedBrowsers
    browser_channel: Optional[str]
    headless: bool
    slow_mo: int
    viewport: Viewport
    locale: str
    timezone: str

    #: Milliseconds.
    default_timeout: int
    navigation_timeout: int
    api_timeout: int

    ignore_https_errors: bool
    record_video: bool
    trace: str
    log_level: str

    @field_validator("base_url", "api_url")
    @classmethod
    def _strip_trailing_slash(cls, value: str) -> str:
        return value.rstrip("/")

    @field_validator("browser", mode="before")
    @classmethod
    def _normalise_enum(cls, value):
        """Accept 'chromium', 'Chromium' or 'CHROMIUM' from the CLI, .env or JSON."""
        return value.upper() if isinstance(value, str) else value

    @field_validator("browser_channel", mode="before")
    @classmethod
    def _empty_string_is_none(cls, value):
        """`.env` files cannot express null, so an empty value means 'not set'."""
        if isinstance(value, str) and not value.strip():
            return None
        return value

    @field_validator("trace")
    @classmethod
    def _validate_trace(cls, value: str) -> str:
        allowed = {"on", "off", "retain-on-failure", "on-first-retry"}
        if value not in allowed:
            raise ValueError(f"trace must be one of {sorted(allowed)}, got '{value}'")
        return value

    @property
    def reports_dir(self) -> Path:
        return ROOT_DIR / "Utils" / "Reports"


def _read_config_file() -> Dict[str, Any]:
    """Maps the camelCase keys of Config/config.json to Settings fields."""
    if not CONFIG_FILE.exists():
        raise FileNotFoundError(f"Configuration file not found: {CONFIG_FILE}")
    with CONFIG_FILE.open(encoding="utf-8") as config_file:
        raw = json.load(config_file)

    mapping = {
        "testEnv": "test_env",
        "baseUrl": "base_url",
        "apiUrl": "api_url",
        "browser": "browser",
        "browserChannel": "browser_channel",
        "headless": "headless",
        "slowMo": "slow_mo",
        "viewport": "viewport",
        "locale": "locale",
        "timezone": "timezone",
        "defaultTimeout": "default_timeout",
        "navigationTimeout": "navigation_timeout",
        "apiTimeout": "api_timeout",
        "ignoreHttpsErrors": "ignore_https_errors",
        "recordVideo": "record_video",
        "trace": "trace",
        "logLevel": "log_level",
    }
    return {mapping[key]: value for key, value in raw.items() if key in mapping}


def _env_var_is_set(field_name: str) -> bool:
    """True when a process environment variable or .env value is set for a field.

    Settings is case-insensitive, so BROWSER_CHANNEL and browser_channel both
    count. Pydantic's init kwargs outrank its environment sources, so config
    values must be omitted for any field supplied by the environment.
    """
    normalized_name = field_name.lower()
    if any(key.lower() == normalized_name for key in os.environ):
        return True
    dotenv_names = dotenv_values(ROOT_DIR / ".env")
    return any(key.lower() == normalized_name for key in dotenv_names)


def load_settings(**overrides: Any) -> Settings:
    """Resolve settings with precedence: CLI override > env / .env > config.json.

    config.json values are passed as init kwargs, which pydantic-settings ranks
    above env vars, so keys supplied by the environment are dropped to let those
    sources win. Explicit CLI overrides still take top priority.
    """
    file_values = {
        key: value for key, value in _read_config_file().items() if not _env_var_is_set(key)
    }
    file_values.update({key: value for key, value in overrides.items() if value is not None})
    return Settings(**file_values)