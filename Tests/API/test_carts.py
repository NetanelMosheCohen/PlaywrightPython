"""Cart API: creation, adding items, quantities and removal."""
import allure
import pytest

from API.Models.cart import Cart, CartCreated
from Tests.test_base import ApiTestBase
from Utils import data_loader

QUANTITIES = data_loader.get("products.json", "cart_quantities")


@allure.epic("Toolshop API")
@allure.feature("Cart")
class TestCart(ApiTestBase):
    @allure.story("Creation")
    @allure.severity(allure.severity_level.BLOCKER)
    @allure.description("POST /carts creates an empty cart and returns its id.")
    @pytest.mark.smoke
    def test_create_cart_returns_an_id(self, carts_client):
        response = carts_client.create()

        response.assert_status(201)
        assert response.as_model(CartCreated).id

    @allure.story("Creation")
    @allure.severity(allure.severity_level.NORMAL)
    @allure.description("Two carts created in a row get different ids.")
    @pytest.mark.regression
    def test_each_cart_gets_a_unique_id(self, carts_client):
        first = carts_client.create().assert_status(201).as_model(CartCreated).id
        second = carts_client.create().assert_status(201).as_model(CartCreated).id

        assert first != second

    @allure.story("Adding items")
    @allure.severity(allure.severity_level.BLOCKER)
    @allure.description("A product added to the cart is returned by GET /carts/{id} with its details.")
    @pytest.mark.smoke
    def test_added_product_appears_in_the_cart(self, shopping_flow, carts_client):
        product = shopping_flow.pick_purchasable_product()
        cart_id = shopping_flow.create_cart()

        carts_client.add_item(cart_id, product.id).assert_status(200)

        cart = carts_client.get_by_id(cart_id).assert_status(200).as_model(Cart)
        item = cart.item_for(product.id)
        assert item is not None, f"Product {product.name} is not in cart {cart_id}"
        assert item.quantity == 1
        assert item.product.name == product.name

    @allure.story("Adding items")
    @allure.severity(allure.severity_level.CRITICAL)
    @allure.description("The requested quantity is stored as sent.")
    @pytest.mark.regression
    @pytest.mark.parametrize("quantity", QUANTITIES, ids=[f"quantity_{value}" for value in QUANTITIES])
    def test_product_is_added_with_the_requested_quantity(self, shopping_flow, carts_client, quantity):
        product = shopping_flow.pick_purchasable_product()
        cart_id = shopping_flow.create_cart()

        carts_client.add_item(cart_id, product.id, quantity).assert_status(200)

        cart = carts_client.get_by_id(cart_id).assert_status(200).as_model(Cart)
        assert cart.item_for(product.id).quantity == quantity

    @allure.story("Adding items")
    @allure.severity(allure.severity_level.NORMAL)
    @allure.description("A cart can hold several different products at once.")
    @pytest.mark.regression
    def test_cart_holds_multiple_products(self, shopping_flow, carts_client):
        products = shopping_flow.first_page().data[:2]
        assert len(products) == 2, "Need at least two products to verify a multi-item cart"
        cart_id = shopping_flow.create_cart()

        for product in products:
            carts_client.add_item(cart_id, product.id).assert_status(200)

        cart = carts_client.get_by_id(cart_id).assert_status(200).as_model(Cart)
        assert {item.product_id for item in cart.cart_items} == {product.id for product in products}

    @allure.story("Updating items")
    @allure.severity(allure.severity_level.CRITICAL)
    @allure.description("Changing the quantity of an item updates the stored cart.")
    @pytest.mark.regression
    def test_quantity_can_be_updated(self, shopping_flow, carts_client):
        product = shopping_flow.pick_purchasable_product()
        cart_id = shopping_flow.cart_with_product(product, quantity=1)

        carts_client.update_quantity(cart_id, product.id, 4).assert_ok()

        cart = carts_client.get_by_id(cart_id).assert_status(200).as_model(Cart)
        assert cart.item_for(product.id).quantity == 4

    @allure.story("Removing items")
    @allure.severity(allure.severity_level.CRITICAL)
    @allure.description("A removed product no longer appears in the cart.")
    @pytest.mark.regression
    def test_product_can_be_removed(self, shopping_flow, carts_client):
        product = shopping_flow.pick_purchasable_product()
        cart_id = shopping_flow.cart_with_product(product)

        carts_client.remove_item(cart_id, product.id).assert_ok()

        cart = carts_client.get_by_id(cart_id).assert_status(200).as_model(Cart)
        assert cart.item_for(product.id) is None

    @allure.story("Negative")
    @allure.severity(allure.severity_level.NORMAL)
    @allure.description("Reading a cart that does not exist returns 404.")
    @pytest.mark.regression
    def test_unknown_cart_returns_not_found(self, carts_client):
        response = carts_client.get_by_id("01HZZZZZZZZZZZZZZZZZZZZZZZ")

        response.assert_status(404)

    @allure.story("Negative")
    @allure.severity(allure.severity_level.NORMAL)
    @allure.description("Adding an unknown product to a valid cart is rejected.")
    @pytest.mark.regression
    def test_unknown_product_cannot_be_added(self, shopping_flow, carts_client):
        cart_id = shopping_flow.create_cart()

        response = carts_client.add_item(cart_id, "01HZZZZZZZZZZZZZZZZZZZZZZZ")

        assert response.status in (404, 422), (
            f"Expected the API to reject an unknown product, got {response.status}: {response.text()[:300]}"
        )

    @allure.story("Isolation")
    @allure.severity(allure.severity_level.CRITICAL)
    @allure.description("Items added to one cart never show up in another cart.")
    @pytest.mark.regression
    def test_carts_are_isolated_from_each_other(self, shopping_flow, carts_client):
        product = shopping_flow.pick_purchasable_product()
        filled_cart = shopping_flow.cart_with_product(product)
        empty_cart = shopping_flow.create_cart()

        cart = carts_client.get_by_id(empty_cart).assert_status(200).as_model(Cart)

        assert cart.cart_items == [], f"Cart {empty_cart} leaked items from {filled_cart}"