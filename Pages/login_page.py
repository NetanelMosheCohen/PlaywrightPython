"""Login page at /auth/login."""
import allure
from playwright.sync_api import Locator, Page

from Pages.base_page import BasePage
from Pages.Components.header import Header
from Pages.register_page import RegisterPage


class LoginPage(BasePage):
    URL_PATH = "/auth/login"
    LOADED_MARKER = "login-form"

    def __init__(self, page: Page):
        super().__init__(page)
        self.header = Header(page)

    @property
    def submit_button(self) -> Locator:
        return self.by_test("login-submit")

    @property
    def login_error(self) -> Locator:
        return self.by_test("login-error")

    @property
    def email_error(self) -> Locator:
        return self.by_test("email-error")

    @property
    def password_error(self) -> Locator:
        return self.by_test("password-error")

    @allure.step("Log in as '{email}'")
    def login(self, email: str, password: str) -> None:
        self.by_test("email").fill(email)
        self.by_test("password").fill(password)
        self.submit_button.click()

    @allure.step("Submit the login form without filling it")
    def submit_empty(self) -> None:
        self.submit_button.click()

    @allure.step("Go to the registration page")
    def go_to_register(self) -> RegisterPage:
        self.by_test("register-link").click()
        return RegisterPage(self.page).wait_until_loaded()