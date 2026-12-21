"""Models for /products, /brands and /categories - derived from real responses."""
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field


class Brand(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    name: str
    slug: Optional[str] = None


class Category(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    name: str
    slug: Optional[str] = None
    parent_id: Optional[str] = None
    sub_categories: Optional[List["Category"]] = None


class ProductImage(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    by_name: str
    by_url: str
    source_name: str
    source_url: str
    file_name: str
    title: str


class ProductSpec(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    product_id: str
    spec_name: str
    spec_value: str
    spec_unit: Optional[str] = None


class Product(BaseModel):
    """A product as returned by /products (list) and /products/{id} (detail)."""

    model_config = ConfigDict(extra="forbid")

    id: str
    name: str
    description: str
    price: float
    is_location_offer: bool
    is_rental: bool
    co2_rating: Optional[str] = None
    in_stock: Optional[bool] = None
    is_eco_friendly: Optional[bool] = None
    product_image: Optional[ProductImage] = None
    category: Optional[Category] = None
    brand: Optional[Brand] = None
    specs: Optional[List[ProductSpec]] = None


class ProductPage(BaseModel):
    """Laravel style pagination envelope used by /products and /products/search."""

    model_config = ConfigDict(extra="forbid", populate_by_name=True)

    current_page: int
    data: List[Product]
    # the API field is literally "from", which is a Python keyword
    from_: Optional[int] = Field(default=None, alias="from")
    last_page: int
    per_page: int
    to: Optional[int] = None
    total: int


Category.model_rebuild()