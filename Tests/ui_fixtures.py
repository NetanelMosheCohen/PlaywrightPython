"""UI fixtures, registered as a plugin by the root conftest.

One browser per xdist worker, a fresh context and page per test. They live here
rather than in ``Tests/UI/conftest.py`` because the E2E suite needs them as well.
"""
from typing import Iterator

import pytest
from playwright.sync_api import Browser as PlaywrightBrowser
from playwright.sync_api import BrowserContext, Page, Playwright

from Config.Browsers.browser import Browser
from Config.Browsers.browser_factory import BrowserFactory
from Config.settings import Settings
from Flows.auth_flow import AuthenticatedUser, AuthFlow
from Pages.account_page import AccountPage
from Pages.category_page import CategoryPage
from Pages.home_page import HomePage
from Pages.login_page import LoginPage
from Pages.product_page import ProductPage
from Pages.register_page import RegisterPage
from Utils.Logs.logger import get_logger
from Utils.Reports import failure_artifacts

logger = get_logger(__name__)


@pytest.fixture(scope="session")
def browser_launcher(playwright_driver: Playwright, settings: Settings) -> Browser:
    return BrowserFactory.get_browser(playwright_driver, settings)


@pytest.fixture(scope="session")
def browser(browser_launcher: Browser) -> Iterator[PlaywrightBrowser]:
    """One browser per xdist worker: expensive to start, safe to share."""
    instance = browser_launcher.launch()
    yield instance
    instance.close()


@pytest.fixture
def context(
    browser: PlaywrightBrowser,
    browser_launcher: Browser,
    settings: Settings,
) -> Iterator[BrowserContext]:
    """A new context per test: no cookie or storage bleed between tests."""
    browser_context = browser_launcher.new_context(browser)
    if settings.trace != "off":
        browser_context.tracing.start(screenshots=True, snapshots=True, sources=False)
    yield browser_context
    browser_context.close()


def _test_failed(request: pytest.FixtureRequest) -> bool:
    return any(
        getattr(getattr(request.node, f"report_{phase}", None), "failed", False)
        for phase in ("setup", "call", "teardown")
    )


def _collect_artifacts(
    page_instance: Page,
    context_instance: BrowserContext,
    request: pytest.FixtureRequest,
    settings: Settings,
) -> None:
    """Screenshot, log and trace on failure; the trace is discarded on success."""
    failed = _test_failed(request)
    test_name = request.node.name

    if failed:
        logger.error("Test '%s' failed - collecting artifacts", test_name)
        failure_artifacts.capture_page(
            page_instance, test_name, settings.reports_dir / "screenshots"
        )
        failure_artifacts.capture_log(test_name)

    # The video file is only written once the page is closed.
    video = page_instance.video if settings.record_video else None
    page_instance.close()
    if failed and video is not None:
        failure_artifacts.capture_video(video, test_name)

    # A test may use more than one page fixture, but a context trace can only be
    # stopped once.
    if settings.trace != "off" and not getattr(request.node, "_trace_stopped", False):
        request.node._trace_stopped = True
        failure_artifacts.capture_trace(
            context_instance, test_name, settings.reports_dir / "traces", failed
        )


@pytest.fixture
def page(
    context: BrowserContext, request: pytest.FixtureRequest, settings: Settings
) -> Iterator[Page]:
    new_page = context.new_page()
    yield new_page
    _collect_artifacts(new_page, context, request, settings)


@pytest.fixture
def authenticated_page(
    context: BrowserContext,
    registered_user: AuthenticatedUser,
    auth_flow: AuthFlow,
    request: pytest.FixtureRequest,
    settings: Settings,
) -> Iterator[Page]:
    """A page that is already signed in.

    The account is created over the API and its JWT injected into localStorage,
    so no test pays for the login form unless the form itself is under test.
    """
    auth_flow.apply_token_to_context(context, registered_user.token)
    new_page = context.new_page()
    yield new_page
    _collect_artifacts(new_page, context, request, settings)


@pytest.fixture
def home_page(page: Page) -> HomePage:
    return HomePage(page)


@pytest.fixture
def product_page(page: Page) -> ProductPage:
    return ProductPage(page)


@pytest.fixture
def login_page(page: Page) -> LoginPage:
    return LoginPage(page)


@pytest.fixture
def register_page(page: Page) -> RegisterPage:
    return RegisterPage(page)


@pytest.fixture
def category_page(page: Page) -> CategoryPage:
    return CategoryPage(page)


@pytest.fixture
def account_page(page: Page) -> AccountPage:
    return AccountPage(page)