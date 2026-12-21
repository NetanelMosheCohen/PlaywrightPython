"""Models for the /carts endpoints."""
from typing import List, Optional

from pydantic import BaseModel, ConfigDict

from API.Models.product import Product


class CartCreated(BaseModel):
    """201 response of POST /carts."""

    model_config = ConfigDict(extra="forbid")

    id: str


class CartItem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    quantity: int
    discount_percentage: Optional[float] = None
    cart_id: str
    product_id: str
    product: Optional[Product] = None


class Cart(BaseModel):
    """200 response of GET /carts/{id}."""

    model_config = ConfigDict(extra="forbid")

    id: str
    additional_discount_percentage: Optional[float] = None
    lat: Optional[float] = None
    lng: Optional[float] = None
    cart_items: List[CartItem] = []

    @property
    def total_quantity(self) -> int:
        return sum(item.quantity for item in self.cart_items)

    def item_for(self, product_id: str) -> Optional[CartItem]:
        return next((item for item in self.cart_items if item.product_id == product_id), None)