"""Signed-in account area at /account."""
from playwright.sync_api import Page

from Pages.base_page import BasePage
from Pages.Components.header import Header


class AccountPage(BasePage):
    URL_PATH = "/account"

    #: Shown only to a signed-in visitor; the app serves /account to everyone
    #: and renders nothing when there is no session.
    LOADED_MARKER = "nav-menu"

    def __init__(self, page: Page):
        super().__init__(page)
        self.header = Header(page)