"""Business flow: create accounts and authenticate.

Registers the user over the API and injects the resulting JWT into the browser
context the same way the application does, so UI tests can start signed in
instead of paying for the login form.
"""
import json
from dataclasses import dataclass
from typing import Optional

import allure
from playwright.sync_api import BrowserContext

from API.Clients.users_client import UsersClient
from API.Models.user import Address, AuthToken, RegisteredUser, RegisterRequest
from Utils import random_utils
from Utils.Logs.logger import get_logger

logger = get_logger(__name__)

#: Key the application uses to persist the bearer token.
AUTH_TOKEN_STORAGE_KEY = "auth-token"


@dataclass
class AuthenticatedUser:
    email: str
    password: str
    token: str
    profile: RegisteredUser

    @property
    def id(self) -> str:
        return self.profile.id


class AuthFlow:
    """Combines the users client with browser-side token injection."""

    def __init__(self, users_client: UsersClient):
        self._users = users_client

    @staticmethod
    def build_registration_payload(
        template: dict,
        email: Optional[str] = None,
        password: Optional[str] = None,
    ) -> RegisterRequest:
        """The email defaults to a per-worker unique address, so parallel runs
        never collide on the API's "email already exists" rule."""
        data = dict(template)
        data["address"] = Address(**data.pop("address"))
        data["email"] = email or data.get("email") or random_utils.unique_email()
        if password:
            data["password"] = password
        return RegisterRequest(**data)

    @allure.step("Flow: create an authenticated user")
    def create_authenticated_user(
        self,
        template: dict,
        email: Optional[str] = None,
        password: Optional[str] = None,
    ) -> AuthenticatedUser:
        payload = self.build_registration_payload(template, email=email, password=password)

        registration = self._users.register(payload)
        registration.assert_status(201)
        profile = registration.as_model(RegisteredUser)

        authentication = self._users.login(payload.email, payload.password)
        authentication.assert_status(200)
        token = authentication.as_model(AuthToken).access_token

        logger.info("Created and authenticated user %s (%s)", payload.email, profile.id)
        return AuthenticatedUser(
            email=payload.email,
            password=payload.password,
            token=token,
            profile=profile,
        )

    @allure.step("Flow: inject the auth token into the browser context")
    def apply_token_to_context(self, context: BrowserContext, token: str) -> None:
        """Seeds localStorage before any page script runs, for every page opened
        in this context. ``json.dumps`` keeps the token inside its literal."""
        script = (
            "(() => {{ try {{ window.localStorage.setItem({key}, {token}); }}"
            " catch (error) {{}} }})()"
        ).format(key=json.dumps(AUTH_TOKEN_STORAGE_KEY), token=json.dumps(token))
        context.add_init_script(script)
