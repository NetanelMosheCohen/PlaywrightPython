"""Client for the /carts endpoints."""
import allure

from API.api_response import ApiResponse
from API.base_client import BaseApiClient


class CartsClient(BaseApiClient):
    resource = "/carts"

    @allure.step("API: create a cart")
    def create(self) -> ApiResponse:
        """POST /carts -> 201 {'id': ...}. Works for guests and signed-in users."""
        return self.post(data={})

    @allure.step("API: add product {product_id} x{quantity} to cart {cart_id}")
    def add_item(self, cart_id: str, product_id: str, quantity: int = 1) -> ApiResponse:
        return self.post(f"/{cart_id}", data={"product_id": product_id, "quantity": quantity})

    @allure.step("API: get cart {cart_id}")
    def get_by_id(self, cart_id: str) -> ApiResponse:
        return self.get(f"/{cart_id}")

    @allure.step("API: change quantity of product {product_id} in cart {cart_id}")
    def update_quantity(self, cart_id: str, product_id: str, quantity: int) -> ApiResponse:
        return self.put(
            f"/{cart_id}/product/quantity",
            data={"product_id": product_id, "quantity": quantity},
        )

    @allure.step("API: remove product {product_id} from cart {cart_id}")
    def remove_item(self, cart_id: str, product_id: str) -> ApiResponse:
        return self.delete(f"/{cart_id}/product/{product_id}")