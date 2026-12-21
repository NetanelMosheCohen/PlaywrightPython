"""Top navigation bar, present on every page."""
import allure
from playwright.sync_api import Locator, Page

from Pages.Components.base_component import BaseComponent


class Header(BaseComponent):
    def __init__(self, page: Page):
        super().__init__(page, page.locator("nav").first)

    @property
    def sign_in_link(self) -> Locator:
        return self.by_test("nav-sign-in")

    @property
    def user_menu_label(self) -> Locator:
        """Replaces 'Sign in' once a user is signed in; its text is the user's name."""
        return self.by_test("nav-menu")

    @property
    def cart_quantity_label(self) -> Locator:
        return self.by_test("cart-quantity")

    @allure.step("Header: open the category '{category_slug}'")
    def go_to_category(self, category_slug: str) -> None:
        """One of hand-tools, power-tools, other, special-tools."""
        self.by_test("nav-categories").click()
        self.by_test(f"nav-{category_slug}").click()

    @allure.step("Header: sign out")
    def sign_out(self) -> None:
        self.user_menu_label.click()
        self.by_test("nav-sign-out").click()