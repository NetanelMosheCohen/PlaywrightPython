"""Authentication UI: the login form and the registration form."""
import allure
import pytest
from playwright.sync_api import expect

from Pages.account_page import AccountPage
from Pages.login_page import LoginPage
from Tests.test_base import UiTestBase
from Utils import data_loader
from Utils.random_utils import unique_email

UI_INVALID_LOGINS = data_loader.cases("users.json", "ui_invalid_logins")


@allure.epic("Toolshop UI")
@allure.feature("Login")
class TestLogin(UiTestBase):
    @allure.story("Happy path")
    @allure.severity(allure.severity_level.BLOCKER)
    @allure.description("A user created over the API can sign in through the form.")
    @pytest.mark.smoke
    def test_registered_user_can_sign_in(self, login_page, registered_user, page):
        login_page.open()

        login_page.login(registered_user.email, registered_user.password)

        account_page = AccountPage(page).wait_until_loaded()
        expect(account_page.header.user_menu_label).to_contain_text(
            registered_user.profile.first_name
        )
        assert "/account" in account_page.url

    @allure.story("Negative")
    @allure.severity(allure.severity_level.CRITICAL)
    @allure.description("Wrong credentials keep the user on the login page and show an error.")
    @pytest.mark.smoke
    @pytest.mark.parametrize("case", UI_INVALID_LOGINS, ids=data_loader.ids(UI_INVALID_LOGINS))
    def test_invalid_credentials_show_an_error(self, login_page, case):
        login_page.open()

        login_page.login(case["email"], case["password"])

        expect(login_page.login_error).to_have_text(case["expected_message"])
        assert "/auth/login" in login_page.url

    @allure.story("Validation")
    @allure.severity(allure.severity_level.NORMAL)
    @allure.description("Submitting an empty form reports both required fields.")
    @pytest.mark.regression
    def test_empty_form_reports_required_fields(self, login_page):
        login_page.open()

        login_page.submit_empty()

        expect(login_page.email_error).to_be_visible()
        expect(login_page.password_error).to_be_visible()

    @allure.story("Session")
    @allure.severity(allure.severity_level.CRITICAL)
    @allure.description("Signing out returns the user to an anonymous session.")
    @pytest.mark.regression
    def test_user_can_sign_out(self, login_page, registered_user, page):
        login_page.open()
        login_page.login(registered_user.email, registered_user.password)
        account_page = AccountPage(page).wait_until_loaded()

        account_page.header.sign_out()

        expect(account_page.header.sign_in_link).to_be_visible()

    @allure.story("Session")
    @allure.severity(allure.severity_level.CRITICAL)
    @allure.description("An anonymous visitor sees no account content and is offered a sign-in link.")
    @pytest.mark.regression
    def test_account_page_is_not_served_to_anonymous_visitors(self, login_page):
        login_page.page.goto("/account", wait_until="domcontentloaded")
        login_page.page.wait_for_url("**/auth/login")
        login_page.wait_until_loaded()

        expect(login_page.header.sign_in_link).to_be_visible()
        expect(login_page.header.user_menu_label).to_be_hidden()

    @allure.story("Navigation")
    @allure.severity(allure.severity_level.MINOR)
    @allure.description("The login page links to the registration form.")
    @pytest.mark.regression
    def test_login_page_links_to_registration(self, login_page):
        login_page.open()

        register_page = login_page.go_to_register()

        expect(register_page.submit_button).to_be_visible()
        assert "/auth/register" in register_page.url


@allure.epic("Toolshop UI")
@allure.feature("Registration")
class TestRegistration(UiTestBase):
    @allure.story("Happy path")
    @allure.severity(allure.severity_level.BLOCKER)
    @allure.description("A new account can be created through the form and used to sign in.")
    @pytest.mark.smoke
    def test_new_account_can_be_created(self, register_page, login_page, register_template):
        form_data = _flatten(register_template)
        register_page.open()

        register_page.register(form_data)

        login_page.wait_until_loaded()
        login_page.login(form_data["email"], form_data["password"])
        expect(login_page.header.user_menu_label).to_contain_text(form_data["first_name"])

    @allure.story("Validation")
    @allure.severity(allure.severity_level.CRITICAL)
    @allure.description("Submitting an empty registration form reports every required field.")
    @pytest.mark.regression
    def test_empty_form_reports_required_fields(self, register_page):
        register_page.open()

        register_page.submit()

        errors = register_page.visible_errors()
        for field in ("first-name", "last-name", "email", "password"):
            assert field in errors, f"No error for '{field}', got {sorted(errors)}"

    @allure.story("Validation")
    @allure.severity(allure.severity_level.NORMAL)
    @allure.description("A malformed email address is rejected before the account is created.")
    @pytest.mark.regression
    def test_malformed_email_is_rejected(self, register_page, register_template):
        form_data = _flatten(register_template)
        form_data["email"] = "not-an-email"
        register_page.open()

        register_page.register(form_data)

        expect(register_page.error_for("email")).to_be_visible()
        assert "/auth/register" in register_page.url

    @allure.story("Validation")
    @allure.severity(allure.severity_level.NORMAL)
    @allure.description("A password shorter than the minimum length is rejected.")
    @pytest.mark.regression
    def test_short_password_is_rejected(self, register_page, register_template):
        form_data = _flatten(register_template)
        form_data["email"] = unique_email()
        form_data["password"] = "Ab1$"
        register_page.open()

        register_page.register(form_data)

        expect(register_page.error_for("password")).to_be_visible()
        assert "/auth/register" in register_page.url


def _flatten(template: dict) -> dict:
    """The registration form is flat; the API payload nests the address."""
    form_data = dict(template)
    form_data.update(form_data.pop("address"))
    return form_data