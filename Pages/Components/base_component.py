"""Base for reusable widgets.

Every component is scoped to a root locator, so the same widget can appear many
times on one page without its locators leaking into the rest of the DOM.
"""
from playwright.sync_api import Locator, Page


class BaseComponent:
    def __init__(self, page: Page, root: Locator):
        self.page = page
        self.root = root

    def by_test(self, value: str) -> Locator:
        return self.root.locator(f"[data-test='{value}']")