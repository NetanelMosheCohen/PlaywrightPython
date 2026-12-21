"""Product details page and adding products to the cart."""
import allure
import pytest
from playwright.sync_api import expect

from Tests.test_base import UiTestBase
from Utils.soft_assert import SoftAssert


@allure.epic("Toolshop UI")
@allure.feature("Product details")
class TestProductDetails(UiTestBase):
    @allure.story("Rendering")
    @allure.severity(allure.severity_level.BLOCKER)
    @allure.description("Opening a product from the grid shows its name, price and add-to-cart button.")
    @pytest.mark.smoke
    def test_product_page_shows_the_details(self, home_page):
        home_page.open()
        expected_name = home_page.first_product.name

        product_page = home_page.open_first_product()

        expect(product_page.product_name).to_have_text(expected_name)
        expect(product_page.unit_price).to_be_visible()
        expect(product_page.add_to_cart_button).to_be_enabled()

    @allure.story("Rendering")
    @allure.severity(allure.severity_level.NORMAL)
    @allure.description("The price on the tile matches the price on the product page.")
    @pytest.mark.regression
    def test_price_matches_the_grid(self, home_page):
        home_page.open()
        tile_price = home_page.first_product.price

        product_page = home_page.open_first_product()

        assert product_page.price_value() == tile_price, (
            f"The grid shows {tile_price}, the product page shows {product_page.price_value()}"
        )

    @allure.story("Rendering")
    @allure.severity(allure.severity_level.NORMAL)
    @allure.description("Opening a product by id renders what the API describes.")
    @pytest.mark.regression
    def test_product_page_matches_the_api(self, product_page, shopping_flow):
        product = shopping_flow.pick_purchasable_product()

        product_page.open_product(product.id)

        with SoftAssert("product page vs API") as soft:
            soft.equal(product_page.product_name.text_content().strip(), product.name, "name")
            soft.equal(product_page.price_value(), product.price, "price")
            soft.true(product_page.add_to_cart_button.is_enabled(), "add to cart is enabled")

    @allure.story("Quantity")
    @allure.severity(allure.severity_level.NORMAL)
    @allure.description("The quantity stepper increases and decreases the value.")
    @pytest.mark.regression
    def test_quantity_stepper_changes_the_value(self, home_page):
        home_page.open()
        product_page = home_page.open_first_product()
        expect(product_page.quantity_input).to_have_value("1")

        product_page.increase_quantity()
        expect(product_page.quantity_input).to_have_value("2")

        product_page.decrease_quantity()
        expect(product_page.quantity_input).to_have_value("1")


@allure.epic("Toolshop UI")
@allure.feature("Cart")
class TestAddToCart(UiTestBase):
    @allure.story("Adding")
    @allure.severity(allure.severity_level.CRITICAL)
    @allure.description("Adding a quantity of three is reflected by the cart badge.")
    @pytest.mark.regression
    def test_adding_several_units_updates_the_badge(self, home_page):
        home_page.open()
        product_page = home_page.open_first_product()

        product_page.set_quantity(3).add_to_cart()

        expect(product_page.header.cart_quantity_label).to_have_text("3")

    @allure.story("Adding")
    @allure.severity(allure.severity_level.NORMAL)
    @allure.description("The cart badge accumulates across two different products.")
    @pytest.mark.regression
    def test_cart_accumulates_several_products(self, home_page):
        home_page.open()
        names = home_page.product_names()[:2]
        assert len(names) == 2, "Need at least two products on the home page"

        for name in names:
            home_page.open()
            home_page.open_product(name).add_to_cart()

        home_page.open()
        expect(home_page.header.cart_quantity_label).to_have_text("2")