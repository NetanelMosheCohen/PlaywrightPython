"""Contract tests: responses must keep matching the published schemas.

These are the tests that break first when the backend changes a field name or a
type, which is exactly what we want them to do.
"""
import allure
import pytest

from Tests.test_base import ApiTestBase
from Utils import schema_validator


@allure.epic("Toolshop API")
@allure.feature("Contracts")
class TestContracts(ApiTestBase):
    @allure.story("Products")
    @allure.severity(allure.severity_level.CRITICAL)
    @allure.description("The product listing keeps the Laravel pagination envelope.")
    @pytest.mark.smoke
    def test_product_listing_matches_the_pagination_schema(self, products_client, json_schemas):
        body = products_client.list().assert_status(200).dict()

        schema_validator.validate(body, json_schemas["pagination_schema"])

    @allure.story("Products")
    @allure.severity(allure.severity_level.CRITICAL)
    @allure.description("Every product in the listing matches the product schema.")
    @pytest.mark.regression
    def test_every_listed_product_matches_the_product_schema(self, products_client, json_schemas):
        body = products_client.list().assert_status(200).dict()

        schema_validator.validate_each(body["data"], json_schemas["product_schema"])

    @allure.story("Products")
    @allure.severity(allure.severity_level.CRITICAL)
    @allure.description("The product detail response matches the product schema, specs included.")
    @pytest.mark.regression
    def test_product_detail_matches_the_product_schema(self, products_client, json_schemas):
        product_id = products_client.list().assert_status(200).dict()["data"][0]["id"]

        body = products_client.get_by_id(product_id).assert_status(200).dict()

        schema_validator.validate(body, json_schemas["product_schema"])

    @allure.story("Products")
    @allure.severity(allure.severity_level.NORMAL)
    @allure.description("Search results reuse the same envelope and product shape as the listing.")
    @pytest.mark.regression
    def test_search_results_match_the_schemas(self, products_client, json_schemas):
        body = products_client.search("tool").assert_status(200).dict()

        schema_validator.validate(body, json_schemas["pagination_schema"])
        schema_validator.validate_each(body["data"], json_schemas["product_schema"])

    @allure.story("Users")
    @allure.severity(allure.severity_level.CRITICAL)
    @allure.description("The registration response matches the user schema and hides the password.")
    @pytest.mark.regression
    def test_registration_response_matches_the_user_schema(
        self, users_client, register_template, json_schemas
    ):
        body = users_client.register_raw(register_template).assert_status(201).dict()

        schema_validator.validate(body, json_schemas["user_schema"])

    @allure.story("Users")
    @allure.severity(allure.severity_level.CRITICAL)
    @allure.description("The profile response keeps matching the user schema.")
    @pytest.mark.regression
    def test_profile_response_matches_the_user_schema(self, authed_users_client, json_schemas):
        body = authed_users_client.me().assert_status(200).dict()

        schema_validator.validate(body, json_schemas["user_schema"])

    @allure.story("Invoices")
    @allure.severity(allure.severity_level.NORMAL)
    @allure.description("The invoice listing is paginated like every other collection.")
    @pytest.mark.regression
    def test_invoice_listing_matches_the_pagination_schema(self, invoices_client, json_schemas):
        body = invoices_client.list().assert_status(200).dict()

        schema_validator.validate(body, json_schemas["pagination_schema"])