"""API fixtures, registered as a plugin by the root conftest.

They live here rather than in ``Tests/API/conftest.py`` because the UI and E2E
suites also need them to create accounts and preconditions.
"""
from typing import Dict, Iterator, Optional

import pytest
from playwright.sync_api import APIRequestContext, Playwright

from API.Clients.account_clients import FavoritesClient, InvoicesClient
from API.Clients.carts_client import CartsClient
from API.Clients.products_client import BrandsClient, CategoriesClient, ProductsClient
from API.Clients.users_client import UsersClient
from Config.settings import Settings
from Flows.auth_flow import AuthenticatedUser, AuthFlow
from Flows.shopping_flow import ShoppingFlow
from Utils import data_loader
from Utils.Logs.logger import get_logger

logger = get_logger(__name__)

DEFAULT_HEADERS = {
    "Accept": "application/json",
}


@pytest.fixture
def api_context(playwright_driver: Playwright, settings: Settings) -> Iterator[APIRequestContext]:
    """Create an isolated anonymous request context for each test."""
    context = playwright_driver.request.new_context(
        base_url=settings.api_url,
        extra_http_headers=DEFAULT_HEADERS,
        timeout=settings.api_timeout,
        ignore_https_errors=settings.ignore_https_errors,
    )
    logger.info("Opened an anonymous API context against %s", settings.api_url)
    yield context
    context.dispose()


@pytest.fixture
def make_api_context(playwright_driver: Playwright, settings: Settings):
    """Factory for extra contexts, for example one carrying a bearer token."""
    created = []

    def _create(headers: Optional[Dict[str, str]] = None) -> APIRequestContext:
        merged = dict(DEFAULT_HEADERS)
        merged.update(headers or {})
        context = playwright_driver.request.new_context(
            base_url=settings.api_url,
            extra_http_headers=merged,
            timeout=settings.api_timeout,
            ignore_https_errors=settings.ignore_https_errors,
        )
        created.append(context)
        return context

    yield _create
    for context in created:
        context.dispose()


@pytest.fixture
def products_client(api_context: APIRequestContext) -> ProductsClient:
    return ProductsClient(api_context)


@pytest.fixture
def brands_client(api_context: APIRequestContext) -> BrandsClient:
    return BrandsClient(api_context)


@pytest.fixture
def categories_client(api_context: APIRequestContext) -> CategoriesClient:
    return CategoriesClient(api_context)


@pytest.fixture
def users_client(api_context: APIRequestContext) -> UsersClient:
    return UsersClient(api_context)


@pytest.fixture
def carts_client(api_context: APIRequestContext) -> CartsClient:
    return CartsClient(api_context)


@pytest.fixture
def anonymous_invoices_client(api_context: APIRequestContext) -> InvoicesClient:
    """A customer-owned resource without a token, to assert it returns 401."""
    return InvoicesClient(api_context)


@pytest.fixture
def register_template() -> dict:
    """Registration payload with a unique email, resolved once per test.

    Function-scoped on purpose: the ``{{unique_email}}`` placeholder resolves on
    each load, so two tests never try to register the same address.
    """
    return data_loader.get("users.json", "register_template")


@pytest.fixture
def auth_flow(users_client: UsersClient) -> AuthFlow:
    return AuthFlow(users_client)


@pytest.fixture
def registered_user(auth_flow: AuthFlow, register_template: dict) -> AuthenticatedUser:
    """A brand new, logged-in account per test, which is what makes ``-n auto``
    safe. The demo API has no customer delete endpoint, so uniqueness is the
    cleanup strategy."""
    return auth_flow.create_authenticated_user(register_template)


@pytest.fixture
def auth_context(make_api_context, registered_user: AuthenticatedUser) -> APIRequestContext:
    """Request context that carries the new user's bearer token."""
    return make_api_context({"Authorization": f"Bearer {registered_user.token}"})


@pytest.fixture
def authed_users_client(auth_context: APIRequestContext) -> UsersClient:
    return UsersClient(auth_context)


@pytest.fixture
def invoices_client(auth_context: APIRequestContext) -> InvoicesClient:
    return InvoicesClient(auth_context)


@pytest.fixture
def favorites_client(auth_context: APIRequestContext) -> FavoritesClient:
    return FavoritesClient(auth_context)


@pytest.fixture
def shopping_flow(products_client: ProductsClient, carts_client: CartsClient) -> ShoppingFlow:
    return ShoppingFlow(products_client, carts_client)