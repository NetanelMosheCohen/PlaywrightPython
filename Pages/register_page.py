"""Registration page at /auth/register."""
from typing import Dict

import allure
from playwright.sync_api import Locator, Page

from Pages.base_page import BasePage
from Pages.Components.header import Header


class RegisterPage(BasePage):
    URL_PATH = "/auth/register"
    LOADED_MARKER = "register-form"

    #: form field -> data-test attribute
    FIELDS = {
        "first_name": "first-name",
        "last_name": "last-name",
        "dob": "dob",
        "postal_code": "postal_code",
        "house_number": "house_number",
        "street": "street",
        "city": "city",
        "state": "state",
        "phone": "phone",
        "email": "email",
        "password": "password",
    }

    def __init__(self, page: Page):
        super().__init__(page)
        self.header = Header(page)

    @property
    def submit_button(self) -> Locator:
        return self.by_test("register-submit")

    def error_for(self, name: str) -> Locator:
        return self.by_test(f"{self.FIELDS.get(name, name)}-error")

    def visible_errors(self) -> Dict[str, str]:
        """All currently shown validation messages, keyed by field."""
        errors: Dict[str, str] = {}
        elements = self.page.locator("[data-test$='-error']")
        for index in range(elements.count()):
            element = elements.nth(index)
            if not element.is_visible():
                continue
            attribute = element.get_attribute("data-test") or ""
            errors[attribute.replace("-error", "")] = " ".join(
                (element.text_content() or "").split()
            )
        return errors

    @allure.step("Submit the registration form")
    def submit(self) -> None:
        self.submit_button.click()

    @allure.step("Register a new account")
    def register(self, user: Dict[str, str]) -> None:
        for name, value in user.items():
            if name == "country":
                # A select that takes an ISO code such as 'NL', not a name.
                self.by_test("country").select_option(value)
            elif name in self.FIELDS:
                self.by_test(self.FIELDS[name]).fill(str(value))
        self.submit()