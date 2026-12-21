"""Home page - the product grid with search, sorting and pagination."""
import allure
from playwright.sync_api import Locator

from Pages.product_grid_page import ProductGridPage


class HomePage(ProductGridPage):
    URL_PATH = "/"
    LOADED_MARKER = "sort"

    @property
    def search_caption(self) -> Locator:
        """'There are no products found.' and the searched-for term."""
        return self.by_test("search-caption")

    @allure.step("Search for '{term}'")
    def search(self, term: str) -> "HomePage":
        self.filters.search(term)
        return self

    @allure.step("Sort the products by '{option_value}'")
    def sort_by(self, option_value: str) -> "HomePage":
        self.filters.sort_by(option_value)
        return self

    def wait_for_grid_change(self, previous_first_name: str) -> "HomePage":
        """The grid is re-rendered in place, so there is no navigation to wait
        for: block until the first tile is no longer the one we started with."""
        self.page.wait_for_function(
            "name => {"
            " const first = document.querySelector(\"a[data-test^='product-']"
            " [data-test='product-name']\");"
            " return first && first.innerText.trim() !== name;"
            "}",
            arg=previous_first_name,
        )
        return self