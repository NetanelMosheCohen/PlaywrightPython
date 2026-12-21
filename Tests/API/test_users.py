"""Account API: registration, login, token handling and profile access."""
import allure
import pytest

from API.Clients.users_client import UsersClient
from API.Models.user import AuthToken, RegisteredUser, UserProfile
from Tests.test_base import ApiTestBase
from Utils import data_loader
from Utils.random_utils import unique_email

INVALID_LOGINS = data_loader.cases("users.json", "invalid_logins")
INVALID_REGISTRATIONS = data_loader.cases("users.json", "invalid_registrations")


@allure.epic("Toolshop API")
@allure.feature("Registration")
class TestRegistration(ApiTestBase):
    @allure.story("Happy path")
    @allure.severity(allure.severity_level.BLOCKER)
    @allure.description("POST /users/register creates the account and echoes back the stored profile.")
    @pytest.mark.smoke
    def test_register_creates_the_account(self, users_client, register_template):
        payload = register_template

        response = users_client.register_raw(payload)

        response.assert_status(201)
        created = response.as_model(RegisteredUser)
        assert created.id
        assert created.email == payload["email"]
        assert created.first_name == payload["first_name"]
        assert created.address.city == payload["address"]["city"]

    @allure.story("Security")
    @allure.severity(allure.severity_level.CRITICAL)
    @allure.description("The registration response must never echo the password back.")
    @pytest.mark.regression
    def test_register_response_does_not_leak_the_password(self, users_client, register_template):
        response = users_client.register_raw(register_template)

        response.assert_status(201)
        body = response.dict()
        assert "password" not in body, f"The response exposes the password: {body}"

    @allure.story("Validation")
    @allure.severity(allure.severity_level.CRITICAL)
    @allure.description("Invalid registration payloads are rejected with 422 and per-field messages.")
    @pytest.mark.regression
    @pytest.mark.parametrize("case", INVALID_REGISTRATIONS, ids=data_loader.ids(INVALID_REGISTRATIONS))
    def test_invalid_registration_is_rejected(self, users_client, case):
        response = users_client.register_raw(case["payload"])

        response.assert_status(case["expected_status"])
        reported = response.field_errors()
        for field in case["expected_fields"]:
            assert field in reported, f"No validation error for '{field}', got {sorted(reported)}"

    @allure.story("Validation")
    @allure.severity(allure.severity_level.CRITICAL)
    @allure.description("Registering the same email twice is refused with 409.")
    @pytest.mark.regression
    def test_duplicate_email_is_refused(self, users_client, register_template):
        users_client.register_raw(register_template).assert_status(201)

        response = users_client.register_raw(register_template)

        response.assert_status(409)
        assert "email" in response.field_errors()


@allure.epic("Toolshop API")
@allure.feature("Authentication")
class TestLogin(ApiTestBase):
    @allure.story("Happy path")
    @allure.severity(allure.severity_level.BLOCKER)
    @allure.description("A freshly registered user can log in and receives a bearer token.")
    @pytest.mark.smoke
    def test_login_returns_a_bearer_token(self, users_client, register_template):
        users_client.register_raw(register_template).assert_status(201)

        response = users_client.login(register_template["email"], register_template["password"])

        response.assert_status(200)
        token = response.as_model(AuthToken)
        assert token.access_token
        assert token.token_type == "bearer"
        assert token.expires_in > 0

    @allure.story("Negative")
    @allure.severity(allure.severity_level.CRITICAL)
    @allure.description("Wrong, unknown or empty credentials never return a token.")
    @pytest.mark.regression
    @pytest.mark.parametrize("case", INVALID_LOGINS, ids=data_loader.ids(INVALID_LOGINS))
    def test_invalid_credentials_are_rejected(self, users_client, case):
        response = users_client.login(case["email"], case["password"])

        response.assert_status(case["expected_status"])
        assert "access_token" not in response.text()
        if case["expected_error"]:
            assert response.error_message() == case["expected_error"]

    @allure.story("Negative")
    @allure.severity(allure.severity_level.NORMAL)
    @allure.description("A correct password for a different account does not grant access.")
    @pytest.mark.regression
    def test_password_of_another_account_is_rejected(self, users_client, register_template):
        users_client.register_raw(register_template).assert_status(201)

        response = users_client.login(unique_email(), register_template["password"])

        response.assert_status(401)


@allure.epic("Toolshop API")
@allure.feature("Profile")
class TestProfile(ApiTestBase):
    @allure.story("Authorized access")
    @allure.severity(allure.severity_level.BLOCKER)
    @allure.description("GET /users/me returns the profile of the token owner.")
    @pytest.mark.smoke
    def test_authenticated_user_reads_own_profile(self, authed_users_client, registered_user):
        response = authed_users_client.me()

        response.assert_status(200)
        profile = response.as_model(UserProfile)
        assert profile.id == registered_user.id
        assert profile.email == registered_user.email

    @allure.story("Unauthorized access")
    @allure.severity(allure.severity_level.CRITICAL)
    @allure.description("GET /users/me without a token is refused with 401.")
    @pytest.mark.smoke
    def test_profile_requires_authentication(self, users_client):
        response = users_client.me()

        response.assert_status(401)
        assert response.error_message() == "Unauthorized"

    @allure.story("Unauthorized access")
    @allure.severity(allure.severity_level.CRITICAL)
    @allure.description("A malformed bearer token is refused with 401.")
    @pytest.mark.regression
    def test_invalid_token_is_refused(self, make_api_context):
        client = UsersClient(make_api_context({"Authorization": "Bearer not-a-real-token"}))

        response = client.me()

        response.assert_status(401)

    @allure.story("Token lifecycle")
    @allure.severity(allure.severity_level.NORMAL)
    @allure.description("GET /users/refresh issues a usable token for the same account.")
    @pytest.mark.regression
    def test_token_can_be_refreshed(self, authed_users_client, make_api_context, registered_user):
        response = authed_users_client.refresh()

        response.assert_status(200)
        refreshed = response.as_model(AuthToken).access_token
        assert refreshed

        with_new_token = UsersClient(make_api_context({"Authorization": f"Bearer {refreshed}"}))
        profile = with_new_token.me().assert_status(200).as_model(UserProfile)
        assert profile.id == registered_user.id

    @allure.story("Authorization matrix")
    @allure.severity(allure.severity_level.CRITICAL)
    @allure.description("Customer-owned resources are unreachable without a token.")
    @pytest.mark.regression
    def test_protected_resources_require_a_token(self, anonymous_invoices_client):
        response = anonymous_invoices_client.list()

        response.assert_status(401)