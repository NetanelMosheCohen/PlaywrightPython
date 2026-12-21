"""A single product tile inside the product grid."""
import re

import allure
from playwright.sync_api import Locator

from Pages.Components.base_component import BaseComponent


class ProductCard(BaseComponent):
    """Root is the anchor that wraps the whole tile."""

    @property
    def name(self) -> str:
        return (self.name_locator.text_content() or "").strip()

    @property
    def name_locator(self) -> Locator:
        return self.by_test("product-name")

    @property
    def price_locator(self) -> Locator:
        return self.by_test("product-price")

    @property
    def price(self) -> float:
        """'$14.15' -> 14.15"""
        digits = re.sub(r"[^\d.]", "", (self.price_locator.text_content() or ""))
        return float(digits) if digits else 0.0

    @allure.step("Open the product card")
    def open(self) -> None:
        self.root.click()