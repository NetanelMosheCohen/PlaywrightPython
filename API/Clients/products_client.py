"""Clients for /products, /brands and /categories."""
from typing import Optional

import allure

from API.api_response import ApiResponse
from API.base_client import BaseApiClient


class ProductsClient(BaseApiClient):
    resource = "/products"

    @allure.step("API: list products")
    def list(
        self,
        page: Optional[int] = None,
        sort: Optional[str] = None,
        by_category: Optional[str] = None,
        by_brand: Optional[str] = None,
        between: Optional[str] = None,
    ) -> ApiResponse:
        """GET /products with the filters the storefront sends.

        ``sort`` accepts "name,asc" | "name,desc" | "price,asc" | "price,desc".
        ``between`` accepts "price,<min>,<max>".
        """
        return self.get(
            params={
                "page": page,
                "sort": sort,
                "by_category": by_category,
                "by_brand": by_brand,
                "between": between,
            }
        )

    @allure.step("API: search products for '{query}'")
    def search(self, query: str, page: Optional[int] = None) -> ApiResponse:
        return self.get("/search", params={"q": query, "page": page})

    @allure.step("API: get product {product_id}")
    def get_by_id(self, product_id: str) -> ApiResponse:
        return self.get(f"/{product_id}")

    @allure.step("API: get products related to {product_id}")
    def related(self, product_id: str) -> ApiResponse:
        return self.get(f"/{product_id}/related")


class BrandsClient(BaseApiClient):
    resource = "/brands"

    @allure.step("API: list brands")
    def list(self) -> ApiResponse:
        return self.get()


class CategoriesClient(BaseApiClient):
    resource = "/categories"

    @allure.step("API: get the category tree")
    def tree(self) -> ApiResponse:
        """Top level categories, each with its sub_categories nested."""
        return self.get("/tree")