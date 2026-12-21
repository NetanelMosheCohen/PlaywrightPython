"""Business flow: pick products and build a cart.

API-first setup, so the UI only has to verify the result instead of clicking
through the catalogue.
"""
from typing import Optional

import allure

from API.Clients.carts_client import CartsClient
from API.Clients.products_client import ProductsClient
from API.Models.cart import CartCreated
from API.Models.product import Product, ProductPage
from Utils.Logs.logger import get_logger

logger = get_logger(__name__)


class ShoppingFlow:
    """Combines the products and carts clients into reusable preconditions."""

    def __init__(self, products_client: ProductsClient, carts_client: CartsClient):
        self._products = products_client
        self._carts = carts_client

    @allure.step("Flow: read the first page of products")
    def first_page(self, **filters) -> ProductPage:
        response = self._products.list(**filters)
        response.assert_status(200)
        return response.as_model(ProductPage)

    @allure.step("Flow: pick an in-stock, non-rental product")
    def pick_purchasable_product(self) -> Product:
        """Rentals and out-of-stock items behave differently in the cart, so
        they are filtered out to keep purchase tests deterministic."""
        for product in self.first_page().data:
            if product.in_stock and not product.is_rental:
                logger.info("Picked product %s (%s)", product.name, product.id)
                return product
        raise AssertionError("No in-stock, non-rental product on the first products page")

    @allure.step("Flow: create a cart")
    def create_cart(self) -> str:
        response = self._carts.create()
        response.assert_status(201)
        return response.as_model(CartCreated).id

    @allure.step("Flow: create a cart holding one product")
    def cart_with_product(self, product: Optional[Product] = None, quantity: int = 1) -> str:
        chosen = product or self.pick_purchasable_product()
        cart_id = self.create_cart()
        self._carts.add_item(cart_id, chosen.id, quantity).assert_status(200)
        return cart_id