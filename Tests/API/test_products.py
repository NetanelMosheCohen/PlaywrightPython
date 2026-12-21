"""Catalogue API: listing, pagination, sorting, filtering, search and details."""
import allure
import pytest

from API.Models.product import Brand, Category, Product, ProductPage
from Tests.test_base import ApiTestBase
from Utils import data_loader
from Utils.soft_assert import SoftAssert

PRODUCTS = data_loader.load("products.json")
SORT_CASES = PRODUCTS["sort_options"]
PRICE_CASES = PRODUCTS["price_ranges"]
SEARCH_CASES = PRODUCTS["search_terms"]


@allure.epic("Toolshop API")
@allure.feature("Products")
class TestProducts(ApiTestBase):
    @allure.story("Listing")
    @allure.severity(allure.severity_level.BLOCKER)
    @allure.description("GET /products returns a populated pagination envelope that matches the contract.")
    @pytest.mark.smoke
    def test_list_products_returns_first_page(self, products_client):
        response = products_client.list()

        response.assert_status(200)
        page = response.as_model(ProductPage)

        assert page.current_page == 1
        assert page.data, "The first page of products is empty"
        assert page.total >= len(page.data)
        assert len(page.data) <= int(page.per_page)

    @allure.story("Listing")
    @allure.severity(allure.severity_level.NORMAL)
    @allure.description("Each product exposes the fields the storefront renders.")
    @pytest.mark.regression
    def test_product_entry_exposes_storefront_fields(self, products_client):
        page = products_client.list().assert_status(200).as_model(ProductPage)
        product = page.data[0]

        with SoftAssert("product fields") as soft:
            soft.true(bool(product.id), "product has an id")
            soft.true(bool(product.name), "product has a name")
            soft.greater(product.price, 0, "price is positive")
            soft.true(product.product_image is not None, "product has an image")
            soft.true(product.category is not None, "product has a category")
            soft.true(product.brand is not None, "product has a brand")

    @allure.story("Pagination")
    @allure.severity(allure.severity_level.CRITICAL)
    @allure.description("Page 2 reports the same totals but returns different products than page 1.")
    @pytest.mark.regression
    def test_second_page_returns_different_products(self, products_client):
        first = products_client.list(page=1).assert_status(200).as_model(ProductPage)
        if first.last_page < 2:
            pytest.skip("The catalogue has a single page, pagination cannot be verified")

        second = products_client.list(page=2).assert_status(200).as_model(ProductPage)

        assert second.current_page == 2
        assert second.total == first.total
        assert {item.id for item in second.data}.isdisjoint({item.id for item in first.data})

    @allure.story("Pagination")
    @allure.severity(allure.severity_level.MINOR)
    @allure.description("Requesting a page beyond the last one yields an empty data array, not an error.")
    @pytest.mark.regression
    def test_page_beyond_last_returns_no_products(self, products_client):
        last_page = products_client.list().assert_status(200).as_model(ProductPage).last_page

        response = products_client.list(page=last_page + 50)

        response.assert_status(200)
        assert response.as_model(ProductPage).data == []

    @allure.story("Sorting")
    @allure.severity(allure.severity_level.CRITICAL)
    @allure.description("The sort parameter orders the result set by the requested field and direction.")
    @pytest.mark.regression
    @pytest.mark.parametrize("case", SORT_CASES, ids=data_loader.ids(SORT_CASES))
    def test_products_are_sorted(self, products_client, case):
        response = products_client.list(sort=case["value"])

        response.assert_status(200)
        values = [getattr(product, case["field"]) for product in response.as_model(ProductPage).data]

        assert values == sorted(values, reverse=case["descending"]), (
            f"Products are not sorted by {case['value']}: {values}"
        )

    @allure.story("Filtering")
    @allure.severity(allure.severity_level.CRITICAL)
    @allure.description("The between=price filter only returns products inside the requested range.")
    @pytest.mark.regression
    @pytest.mark.parametrize("case", PRICE_CASES, ids=data_loader.ids(PRICE_CASES))
    def test_price_filter_respects_boundaries(self, products_client, case):
        response = products_client.list(between=case["between"])

        response.assert_status(200)
        prices = [product.price for product in response.as_model(ProductPage).data]

        assert prices, f"No products priced between {case['min']} and {case['max']}"
        assert all(case["min"] <= price <= case["max"] for price in prices), (
            f"Prices outside {case['min']}-{case['max']}: {prices}"
        )

    @allure.story("Filtering")
    @allure.severity(allure.severity_level.NORMAL)
    @allure.description("Filtering by category id returns only products of that category.")
    @pytest.mark.regression
    def test_category_filter_returns_matching_products_only(self, products_client, categories_client):
        categories = categories_client.tree().assert_status(200).as_models(Category)
        leaf = next(
            (child for parent in categories for child in (parent.sub_categories or [])),
            None,
        )
        assert leaf is not None, "The category tree exposes no sub categories to filter on"

        response = products_client.list(by_category=leaf.id)

        response.assert_status(200)
        products = response.as_model(ProductPage).data
        assert products, f"No products in category {leaf.name}"
        assert all(product.category.id == leaf.id for product in products)

    @allure.story("Filtering")
    @allure.severity(allure.severity_level.NORMAL)
    @allure.description("Filtering by brand id returns only products of that brand.")
    @pytest.mark.regression
    def test_brand_filter_returns_matching_products_only(self, products_client, brands_client):
        brand = brands_client.list().assert_status(200).as_models(Brand)[0]

        response = products_client.list(by_brand=brand.id)

        response.assert_status(200)
        products = response.as_model(ProductPage).data
        assert products, f"No products for brand {brand.name}"
        assert all(product.brand.id == brand.id for product in products)

    @allure.story("Search")
    @allure.severity(allure.severity_level.CRITICAL)
    @allure.description("Search returns matching products, and an empty set for nonsense terms.")
    @pytest.mark.smoke
    @pytest.mark.parametrize("case", SEARCH_CASES, ids=data_loader.ids(SEARCH_CASES))
    def test_search_returns_expected_results(self, products_client, case):
        response = products_client.search(case["query"])

        response.assert_status(200)
        products = response.as_model(ProductPage).data

        if case["expect_results"]:
            assert products, f"No results for '{case['query']}'"
            assert any(case["query"].lower() in product.name.lower() for product in products), (
                f"None of the results mention '{case['query']}': {[p.name for p in products]}"
            )
        else:
            assert products == [], f"Unexpected results for '{case['query']}'"

    @allure.story("Details")
    @allure.severity(allure.severity_level.BLOCKER)
    @allure.description("GET /products/{id} returns the same product as the listing, plus its specifications.")
    @pytest.mark.smoke
    def test_product_details_match_the_listing(self, products_client):
        listed = products_client.list().assert_status(200).as_model(ProductPage).data[0]

        response = products_client.get_by_id(listed.id)

        response.assert_status(200)
        detailed = response.as_model(Product)
        assert detailed.id == listed.id
        assert detailed.name == listed.name
        assert detailed.price == listed.price

    @allure.story("Details")
    @allure.severity(allure.severity_level.NORMAL)
    @allure.description("An unknown product id returns 404 with an explanatory message.")
    @pytest.mark.regression
    def test_unknown_product_id_returns_not_found(self, products_client):
        response = products_client.get_by_id(PRODUCTS["unknown_product_id"])

        response.assert_status(404)
        assert response.error_message() == "Requested item not found"

    @allure.story("Details")
    @allure.severity(allure.severity_level.MINOR)
    @allure.description("Related products never include the product itself.")
    @pytest.mark.regression
    def test_related_products_exclude_the_product_itself(self, products_client):
        product = products_client.list().assert_status(200).as_model(ProductPage).data[0]

        response = products_client.related(product.id)

        response.assert_status(200)
        related = response.as_models(Product)
        assert related, f"No related products for {product.name}"
        assert product.id not in [item.id for item in related]

    @allure.story("Performance")
    @allure.severity(allure.severity_level.MINOR)
    @allure.description("The product listing responds within an acceptable time budget.")
    @pytest.mark.regression
    def test_product_listing_responds_quickly(self, products_client):
        response = products_client.list()

        response.assert_status(200)
        response.assert_faster_than(3000)


@allure.epic("Toolshop API")
@allure.feature("Taxonomy")
class TestTaxonomy(ApiTestBase):
    @allure.story("Categories")
    @allure.severity(allure.severity_level.NORMAL)
    @allure.description("The category tree exposes top level categories with nested sub categories.")
    @pytest.mark.smoke
    def test_category_tree_is_nested(self, categories_client):
        response = categories_client.tree()

        response.assert_status(200)
        categories = response.as_models(Category)
        assert categories, "The category tree is empty"
        assert any(category.sub_categories for category in categories), (
            "No category exposes sub categories"
        )

    @allure.story("Brands")
    @allure.severity(allure.severity_level.NORMAL)
    @allure.description("GET /brands returns every brand with an id and a name.")
    @pytest.mark.regression
    def test_brands_are_listed(self, brands_client):
        response = brands_client.list()

        response.assert_status(200)
        brands = response.as_models(Brand)
        assert brands, "No brands returned"
        assert all(brand.name for brand in brands)