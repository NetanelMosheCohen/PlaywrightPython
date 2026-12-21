"""Client for the /users endpoints."""
from typing import Any, Dict

import allure

from API.api_response import ApiResponse
from API.base_client import BaseApiClient
from API.Models.user import RegisterRequest


class UsersClient(BaseApiClient):
    resource = "/users"

    @allure.step("API: register a new user")
    def register(self, payload: RegisterRequest) -> ApiResponse:
        """POST /users/register -> 201 with the created user."""
        return self.post("/register", data=payload.model_dump())

    @allure.step("API: register with a raw payload")
    def register_raw(self, payload: Dict[str, Any]) -> ApiResponse:
        """Same endpoint, unvalidated body - for negative tests."""
        return self.post("/register", data=payload)

    @allure.step("API: login as {email}")
    def login(self, email: str, password: str) -> ApiResponse:
        """POST /users/login -> 200 with an access_token, or 401."""
        return self.post("/login", data={"email": email, "password": password})

    @allure.step("API: get the current user profile")
    def me(self) -> ApiResponse:
        """GET /users/me -> 200 for an authenticated context, 401 otherwise."""
        return self.get("/me")

    @allure.step("API: refresh the access token")
    def refresh(self) -> ApiResponse:
        return self.get("/refresh")