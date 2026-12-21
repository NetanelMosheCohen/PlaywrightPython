"""Storefront UI: the product grid, search, sorting and pagination."""
import allure
import pytest
from playwright.sync_api import expect

from Tests.test_base import UiTestBase
from Utils import data_loader

PRODUCTS = data_loader.load("products.json")
SORT_CASES = PRODUCTS["sort_options"]
SEARCH_CASES = PRODUCTS["search_terms"]


@allure.epic("Toolshop UI")
@allure.feature("Home page")
class TestHomePage(UiTestBase):
    @allure.story("Catalogue")
    @allure.severity(allure.severity_level.BLOCKER)
    @allure.description("The home page renders a product grid with names and prices.")
    @pytest.mark.smoke
    def test_home_page_shows_products(self, home_page):
        home_page.open()

        expect(home_page.first_product.name_locator).to_be_visible()
        expect(home_page.first_product.price_locator).to_be_visible()
        assert home_page.product_count() > 0, "The product grid is empty"

    @allure.story("Catalogue")
    @allure.severity(allure.severity_level.NORMAL)
    @allure.description("Every tile carries a non-empty name and a positive price.")
    @pytest.mark.regression
    def test_every_tile_has_a_name_and_a_price(self, home_page):
        home_page.open()

        names = home_page.product_names()
        prices = home_page.product_prices()

        assert names, "No product names rendered"
        assert all(names), f"Some tiles have no name: {names}"
        assert len(prices) == len(names), "Some tiles are missing a price"
        assert all(price > 0 for price in prices), f"Non-positive prices: {prices}"

    @allure.story("Search")
    @allure.severity(allure.severity_level.BLOCKER)
    @allure.description("Searching narrows the grid down to matching products.")
    @pytest.mark.smoke
    @pytest.mark.parametrize("case", SEARCH_CASES, ids=data_loader.ids(SEARCH_CASES))
    def test_search_filters_the_grid(self, home_page, case):
        home_page.open()

        home_page.search(case["query"])

        if case["expect_results"]:
            expect(home_page.first_product.name_locator).to_be_visible()
            names = home_page.product_names()
            assert any(case["query"].lower() in name.lower() for name in names), (
                f"None of the tiles mention '{case['query']}': {names}"
            )
        else:
            expect(home_page.search_caption).to_be_visible()
            assert home_page.product_count() == 0, (
                f"Unexpected tiles for '{case['query']}': {home_page.product_names()}"
            )

    @allure.story("Sorting")
    @allure.severity(allure.severity_level.CRITICAL)
    @allure.description("The sort dropdown reorders the grid as requested.")
    @pytest.mark.regression
    @pytest.mark.parametrize("case", SORT_CASES, ids=data_loader.ids(SORT_CASES))
    def test_grid_is_sorted(self, home_page, case):
        home_page.open()
        first_before = home_page.product_names()[0]

        home_page.sort_by(case["value"])
        home_page.wait_for_grid_change(first_before)

        values = (
            home_page.product_names() if case["field"] == "name" else home_page.product_prices()
        )
        assert values == sorted(values, reverse=case["descending"]), (
            f"The grid is not sorted by {case['value']}: {values}"
        )

    @allure.story("Navigation")
    @allure.severity(allure.severity_level.NORMAL)
    @allure.description("The header links lead to the category pages.")
    @pytest.mark.regression
    def test_header_navigates_to_a_category(self, home_page, category_page):
        home_page.open()

        home_page.header.go_to_category("hand-tools")

        category_page.wait_until_loaded()
        assert "/category/hand-tools" in category_page.url
        assert category_page.product_count() > 0, "The category page shows no products"