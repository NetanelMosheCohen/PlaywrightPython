"""Product details page at /product/<id>."""
import re

import allure
from playwright.sync_api import Locator, Page

from Pages.base_page import BasePage
from Pages.Components.header import Header


class ProductPage(BasePage):
    URL_PATH = "/product"
    LOADED_MARKER = "add-to-cart"

    def __init__(self, page: Page):
        super().__init__(page)
        self.header = Header(page)

    @allure.step("Open the product page for {product_id}")
    def open_product(self, product_id: str) -> "ProductPage":
        self.open(f"/product/{product_id}")
        return self

    @property
    def product_name(self) -> Locator:
        return self.by_test("product-name")

    @property
    def unit_price(self) -> Locator:
        return self.by_test("unit-price")

    @property
    def quantity_input(self) -> Locator:
        return self.by_test("quantity")

    @property
    def add_to_cart_button(self) -> Locator:
        return self.by_test("add-to-cart")

    @property
    def alert_message(self) -> Locator:
        """Toast such as 'Product added to shopping cart.'"""
        return self.page.get_by_role("alert")

    def price_value(self) -> float:
        digits = re.sub(r"[^\d.]", "", (self.unit_price.text_content() or ""))
        return float(digits) if digits else 0.0

    @allure.step("Set the quantity to {quantity}")
    def set_quantity(self, quantity: int) -> "ProductPage":
        self.quantity_input.fill(str(quantity))
        return self

    @allure.step("Increase the quantity")
    def increase_quantity(self) -> "ProductPage":
        self.by_test("increase-quantity").click()
        return self

    @allure.step("Decrease the quantity")
    def decrease_quantity(self) -> "ProductPage":
        self.by_test("decrease-quantity").click()
        return self

    @allure.step("Add the product to the cart")
    def add_to_cart(self) -> "ProductPage":
        """The toast is the only reliable signal: the cart badge is already
        visible on a repeat add, so waiting for it would return immediately."""
        self.add_to_cart_button.click()
        self.alert_message.first.wait_for(state="visible")
        return self

    @allure.step("Add the product to favourites")
    def add_to_favorites(self) -> "ProductPage":
        self.by_test("add-to-favorites").click()
        return self