"""Shared behaviour of every page that renders the product grid."""
import re
from typing import List

import allure
from playwright.sync_api import Locator, Page

from Pages.base_page import BasePage
from Pages.Components.filters_panel import FiltersPanel
from Pages.Components.header import Header
from Pages.Components.product_card import ProductCard
from Pages.product_page import ProductPage


class ProductGridPage(BasePage):
    """Base for the storefront listings: the home page and the category pages."""

    #: Only the anchor carries a product id, but its name and price children
    #: share the same ``product-`` prefix, so the tag is part of the selector.
    TILE_SELECTOR = "a[data-test^='product-']"

    def __init__(self, page: Page):
        super().__init__(page)
        self.header = Header(page)
        self.filters = FiltersPanel(page)

    @property
    def _product_tiles(self) -> Locator:
        return self.page.locator(self.TILE_SELECTOR)

    @property
    def first_product(self) -> ProductCard:
        return ProductCard(self.page, self._product_tiles.first)

    def wait_until_loaded(self) -> "ProductGridPage":
        """The grid arrives from an XHR, so it lags behind the page load."""
        super().wait_until_loaded()
        self._product_tiles.first.wait_for(state="visible")
        return self

    def product_count(self) -> int:
        return self._product_tiles.count()

    def product_names(self) -> List[str]:
        return [
            name.strip()
            for name in self._product_tiles.locator(
                "[data-test='product-name']"
            ).all_text_contents()
        ]

    def product_prices(self) -> List[float]:
        prices = []
        for price in self._product_tiles.locator(
            "[data-test='product-price']"
        ).all_text_contents():
            digits = re.sub(r"[^\d.]", "", price)
            if digits:
                prices.append(float(digits))
        return prices

    def product_by_name(self, name: str) -> ProductCard:
        """The tile whose own name element reads exactly ``name``."""
        tile = self._product_tiles.filter(
            has=self.page.locator(
                "[data-test='product-name']",
                has_text=re.compile(f"^\\s*{re.escape(name)}\\s*$"),
            )
        ).first
        return ProductCard(self.page, tile)

    @allure.step("Open the product '{name}'")
    def open_product(self, name: str) -> ProductPage:
        self.product_by_name(name).open()
        return ProductPage(self.page).wait_until_loaded()

    @allure.step("Open the first product in the grid")
    def open_first_product(self) -> ProductPage:
        self.first_product.open()
        return ProductPage(self.page).wait_until_loaded()