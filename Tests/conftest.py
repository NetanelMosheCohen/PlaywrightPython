"""Root fixtures: CLI options, settings, logging and reporting hooks."""
import json
from pathlib import Path
from typing import Any, Dict, Iterator, Optional

import pytest
from playwright.sync_api import Playwright, sync_playwright

from Config.settings import ROOT_DIR, Settings, load_settings
from Utils.Logs.logger import configure_logging, get_logger
from Utils.Reports import allure_helpers

logger = get_logger(__name__)

#: Loaded as plugins rather than per-suite conftests: UI tests create their
#: account over the API, and E2E tests need both layers.
pytest_plugins = ["Tests.api_fixtures", "Tests.ui_fixtures"]


def pytest_addoption(parser: pytest.Parser) -> None:
    group = parser.getgroup("automation", "Automation framework options")
    group.addoption(
        "--env",
        action="store",
        default=None,
        help="Environment label for the report; the URLs come from --base-url/--api-url",
    )
    group.addoption("--base-url", action="store", default=None, help="Override the web application URL")
    group.addoption("--api-url", action="store", default=None, help="Override the API base URL")
    group.addoption(
        "--browser-name",
        action="store",
        default=None,
        choices=["chromium", "firefox", "webkit"],
        help="Browser engine to run UI tests on",
    )
    group.addoption(
        "--browser-channel",
        action="store",
        default=None,
        help="Branded build to use, e.g. msedge or chrome",
    )
    group.addoption("--headed", action="store_true", default=False, help="Run the browser with a visible window")
    group.addoption("--headless", action="store_true", default=False, help="Force headless, overriding config.json")
    group.addoption("--slow-mo", action="store", type=int, default=None, help="Delay each action by N ms")
    group.addoption(
        "--insecure-tls",
        action="store_true",
        default=False,
        help="Accept untrusted certificates - needed behind a TLS-intercepting proxy",
    )
    group.addoption(
        "--framework-log-level",
        action="store",
        default=None,
        help="Log level for the framework's own logger (pytest owns --log-level)",
    )


@pytest.fixture(scope="session")
def settings(request: pytest.FixtureRequest) -> Settings:
    """Precedence: CLI option > env var / .env > Config/config.json > defaults.

    An invalid value raises here, so the run fails before any test starts.
    """
    option = request.config.getoption
    overrides = {
        "test_env": option("--env"),
        "base_url": option("--base-url"),
        "api_url": option("--api-url"),
        "browser": option("--browser-name"),
        "browser_channel": option("--browser-channel"),
        "slow_mo": option("--slow-mo"),
        "log_level": option("--framework-log-level"),
    }
    if option("--headed") and option("--headless"):
        raise pytest.UsageError("--headed and --headless are mutually exclusive")
    if option("--headed"):
        overrides["headless"] = False
    if option("--headless"):
        overrides["headless"] = True
    if option("--insecure-tls"):
        overrides["ignore_https_errors"] = True

    resolved = load_settings(**overrides)
    configure_logging(resolved.log_level)
    logger.info(
        "Run configuration: env=%s base_url=%s api_url=%s browser=%s channel=%s headless=%s",
        resolved.test_env,
        resolved.base_url,
        resolved.api_url,
        resolved.browser.value,
        resolved.browser_channel,
        resolved.headless,
    )
    return resolved


@pytest.fixture(scope="session")
def playwright_driver() -> Iterator[Playwright]:
    """One driver per worker, shared by the API and UI layers.

    A second ``sync_playwright()`` in the same process would spawn another
    greenlet loop, which E2E tests would then have to juggle.
    """
    with sync_playwright() as driver:
        yield driver


@pytest.fixture(scope="session", autouse=True)
def allure_environment(settings: Settings, request: pytest.FixtureRequest) -> None:
    results_dir = _allure_results_dir(request.config, settings)
    if results_dir is None:
        return
    allure_helpers.write_environment(
        results_dir,
        {
            "Environment": settings.test_env,
            "Web.URL": settings.base_url,
            "API.URL": settings.api_url,
            "Browser": settings.browser.value,
            "Browser.Channel": settings.browser_channel or "default",
            "Headless": settings.headless,
            "Viewport": f"{settings.viewport.width}x{settings.viewport.height}",
        },
    )
    allure_helpers.write_categories(results_dir)


def _allure_results_dir(config: pytest.Config, settings: Settings) -> Optional[Path]:
    configured = config.getoption("--alluredir", default=None)
    if configured:
        return Path(configured)
    return settings.reports_dir / "allure-results"


@pytest.hookimpl(hookwrapper=True, tryfirst=True)
def pytest_runtest_makereport(item: pytest.Item, call):
    """Expose the phase reports so fixtures can tell whether the test failed."""
    outcome = yield
    report = outcome.get_result()
    setattr(item, f"report_{report.when}", report)


def pytest_configure(config: pytest.Config) -> None:
    for folder in ("allure-results", "screenshots", "traces", "videos"):
        (ROOT_DIR / "Utils" / "Reports" / folder).mkdir(parents=True, exist_ok=True)


#: Suite folder under Tests/ -> marker applied to everything inside it.
SUITE_MARKERS = {"API": "api", "UI": "ui", "E2E": "e2e"}


def pytest_collection_modifyitems(items) -> None:
    """Tag every test with the marker of the suite folder it lives in, so
    ``pytest -m ui`` works without repeating what the location already says."""
    tests_root = ROOT_DIR / "Tests"
    for item in items:
        try:
            relative = Path(str(item.fspath)).relative_to(tests_root)
        except ValueError:
            continue
        marker = SUITE_MARKERS.get(relative.parts[0] if relative.parts else "")
        if marker:
            item.add_marker(getattr(pytest.mark, marker))


@pytest.fixture(scope="session")
def json_schemas() -> Dict[str, Any]:
    """Every JSON schema in TestData/Schemas, keyed by file stem."""
    schemas_dir = ROOT_DIR / "TestData" / "Schemas"
    schemas = {
        path.stem: json.loads(path.read_text(encoding="utf-8"))
        for path in schemas_dir.glob("*.json")
    }
    if not schemas:
        raise FileNotFoundError(f"No JSON schemas found in {schemas_dir}")
    return schemas