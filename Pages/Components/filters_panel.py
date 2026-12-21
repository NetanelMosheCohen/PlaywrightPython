"""Search box and sort control."""
import allure
from playwright.sync_api import Locator, Page

from Pages.Components.base_component import BaseComponent


class FiltersPanel(BaseComponent):
    """Shared by the home page and the category pages."""

    def __init__(self, page: Page):
        super().__init__(page, page.locator("body"))

    @property
    def _sort_select(self) -> Locator:
        return self.by_test("sort")

    @allure.step("Search for '{term}'")
    def search(self, term: str) -> None:
        self.by_test("search-query").fill(term)
        with self.page.expect_response(lambda response: "/products/search" in response.url):
            self.by_test("search-submit").click()

    @allure.step("Sort by '{option_value}'")
    def sort_by(self, option_value: str) -> None:
        """One of name,asc | name,desc | price,asc | price,desc |
        co2_rating,asc | co2_rating,desc."""
        self._sort_select.select_option(option_value)