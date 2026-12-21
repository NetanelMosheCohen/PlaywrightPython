"""End-to-end journeys: API for setup, UI for the behaviour under test, API to verify."""
import allure
import pytest
from playwright.sync_api import expect

from API.Models.cart import Cart
from Pages.account_page import AccountPage
from Pages.product_page import ProductPage
from Tests.test_base import E2eTestBase


@allure.epic("Toolshop E2E")
@allure.feature("Shopping journey")
class TestShoppingJourney(E2eTestBase):
    @allure.story("Authenticated session")
    @allure.severity(allure.severity_level.BLOCKER)
    @allure.description(
        "A user created over the API is signed in by injecting its token, so the "
        "account page renders without touching the login form."
    )
    @pytest.mark.smoke
    def test_api_created_user_is_signed_in_in_the_browser(
        self, authenticated_page, registered_user
    ):
        account_page = AccountPage(authenticated_page)

        account_page.open()

        expect(account_page.header.user_menu_label).to_contain_text(
            registered_user.profile.first_name
        )
        assert "/account" in account_page.path

    @allure.story("Cart")
    @allure.severity(allure.severity_level.CRITICAL)
    @allure.description(
        "Precondition over the API (product chosen), action in the UI (add to cart), "
        "verification in the UI (cart badge)."
    )
    @pytest.mark.e2e
    def test_product_chosen_via_api_can_be_added_in_the_ui(self, page, shopping_flow):
        product = shopping_flow.pick_purchasable_product()
        product_page = ProductPage(page)
        product_page.open_product(product.id)

        product_page.set_quantity(2).add_to_cart()

        expect(product_page.header.cart_quantity_label).to_have_text("2")

    @allure.story("Cross-layer consistency")
    @allure.severity(allure.severity_level.CRITICAL)
    @allure.description(
        "A cart built over the API holds exactly what the API reports, and the "
        "storefront renders the same product for that id."
    )
    @pytest.mark.e2e
    def test_api_cart_and_ui_product_agree(self, page, shopping_flow, carts_client):
        product = shopping_flow.pick_purchasable_product()
        cart_id = shopping_flow.cart_with_product(product, quantity=2)

        cart = carts_client.get_by_id(cart_id).assert_status(200).as_model(Cart)
        product_page = ProductPage(page)
        product_page.open_product(product.id)

        assert cart.total_quantity == 2
        assert cart.item_for(product.id).product.name == product.name
        expect(product_page.product_name).to_have_text(product.name)

    @allure.story("Cross-layer consistency")
    @allure.severity(allure.severity_level.NORMAL)
    @allure.description("Every product the API lists for a sort order is rendered by the grid.")
    @pytest.mark.e2e
    def test_storefront_grid_matches_the_api_listing(self, home_page, shopping_flow):
        api_names = [product.name for product in shopping_flow.first_page(sort="name,asc").data]

        home_page.open()
        first_before = home_page.product_names()[0]
        home_page.sort_by("name,asc")
        home_page.wait_for_grid_change(first_before)

        ui_names = home_page.product_names()
        assert ui_names == api_names[: len(ui_names)], (
            f"The grid and the API disagree.\n  UI:  {ui_names}\n  API: {api_names}"
        )

    @allure.story("Favourites")
    @allure.severity(allure.severity_level.NORMAL)
    @allure.description(
        "A favourite added in the UI is persisted, and the API confirms it for the same account."
    )
    @pytest.mark.e2e
    def test_favourite_added_in_the_ui_is_stored_for_the_account(
        self, authenticated_page, shopping_flow, favorites_client
    ):
        product = shopping_flow.pick_purchasable_product()
        product_page = ProductPage(authenticated_page)
        product_page.open_product(product.id)

        product_page.add_to_favorites()

        expect(product_page.alert_message).to_be_visible()
        favorites = favorites_client.list().assert_status(200).list()
        assert favorites, "The API reports no favourites for this account"