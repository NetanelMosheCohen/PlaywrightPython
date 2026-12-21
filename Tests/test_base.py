"""Base classes for test suites.

A test class inherits the base of its layer, which tags the whole suite with the
right marker. No fixtures are forced here: each test asks for exactly the ones it
needs, so a test using ``authenticated_page`` does not also build an anonymous one.
"""
import pytest


class TestBase:
    @pytest.fixture(autouse=True)
    def _initialise_settings(self, settings):
        """Resolves the session settings and configures logging before any test."""
        self.settings = settings


@pytest.mark.api
class ApiTestBase(TestBase):
    """Request contexts come from Tests/api_fixtures.py."""


@pytest.mark.ui
class UiTestBase(TestBase):
    """Browser contexts come from Tests/ui_fixtures.py."""


@pytest.mark.e2e
class E2eTestBase(TestBase):
    """Journeys that set up over the API and verify in the UI."""