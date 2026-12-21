"""Clients for the customer-owned collections. Both require a bearer token."""
from typing import Optional

import allure

from API.api_response import ApiResponse
from API.base_client import BaseApiClient


class InvoicesClient(BaseApiClient):
    resource = "/invoices"

    @allure.step("API: list invoices")
    def list(self, page: Optional[int] = None) -> ApiResponse:
        """GET /invoices -> 200 for the token owner, 401 without a token."""
        return self.get(params={"page": page})


class FavoritesClient(BaseApiClient):
    resource = "/favorites"

    @allure.step("API: list favorites")
    def list(self) -> ApiResponse:
        return self.get()