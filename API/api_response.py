"""Wrapper around Playwright's APIResponse.

Adds readable status assertions, pydantic parsing and timing, so tests never
touch the raw Playwright object.
"""
import json
from typing import Any, Dict, List, Optional, Type, TypeVar

from playwright.sync_api import APIResponse
from pydantic import BaseModel, ValidationError

TModel = TypeVar("TModel", bound=BaseModel)


class ApiResponse:
    def __init__(self, response: APIResponse, method: str, url: str, elapsed_ms: float):
        self._response = response
        self.method = method
        self.url = url
        self.elapsed_ms = elapsed_ms

    @property
    def status(self) -> int:
        return self._response.status

    @property
    def status_text(self) -> str:
        return self._response.status_text

    @property
    def ok(self) -> bool:
        return self._response.ok

    def text(self) -> str:
        return self._response.text()

    def json(self) -> Any:
        """Parsed body. Raises a readable error when the body is not JSON."""
        try:
            return self._response.json()
        except (json.JSONDecodeError, ValueError) as error:
            raise AssertionError(
                f"{self.method} {self.url} returned a non-JSON body "
                f"(status {self.status}): {self.text()[:500]}"
            ) from error

    def dict(self) -> Dict[str, Any]:
        body = self.json()
        if not isinstance(body, dict):
            raise AssertionError(f"{self.method} {self.url} returned {type(body).__name__}, expected an object")
        return body

    def list(self) -> List[Any]:
        body = self.json()
        if not isinstance(body, list):
            raise AssertionError(f"{self.method} {self.url} returned {type(body).__name__}, expected an array")
        return body

    def assert_status(self, expected: int) -> "ApiResponse":
        if self.status != expected:
            raise AssertionError(
                f"{self.method} {self.url}\n"
                f"  expected status {expected}, got {self.status} ({self.status_text})\n"
                f"  body: {self.text()[:800]}"
            )
        return self

    def assert_ok(self) -> "ApiResponse":
        if not self.ok:
            raise AssertionError(
                f"{self.method} {self.url} failed with {self.status} ({self.status_text})\n"
                f"  body: {self.text()[:800]}"
            )
        return self

    def assert_faster_than(self, max_ms: float) -> "ApiResponse":
        if self.elapsed_ms > max_ms:
            raise AssertionError(
                f"{self.method} {self.url} took {self.elapsed_ms:.0f} ms, limit is {max_ms:.0f} ms"
            )
        return self

    def as_model(self, model: Type[TModel]) -> TModel:
        """Validating against a pydantic model doubles as a contract check."""
        try:
            return model.model_validate(self.json())
        except ValidationError as error:
            raise AssertionError(
                f"{self.method} {self.url} does not match {model.__name__}:\n{error}"
            ) from error

    def as_models(self, model: Type[TModel]) -> List[TModel]:
        try:
            return [model.model_validate(item) for item in self.list()]
        except ValidationError as error:
            raise AssertionError(
                f"{self.method} {self.url} does not match List[{model.__name__}]:\n{error}"
            ) from error

    def _json_or_none(self) -> Any:
        """Parsed body, or None when it is not JSON.

        Error helpers are called on failure responses (401/404/409/422), which a
        proxy or gateway may answer with an HTML page. Those helpers promise to
        degrade gracefully, so a non-JSON body must not raise here.
        """
        try:
            return self.json()
        except AssertionError:
            return None

    def error_message(self) -> Optional[str]:
        """The API reports errors as {'message': ...} or {'error': ...}."""
        body = self._json_or_none()
        if isinstance(body, dict):
            for key in ("message", "error"):
                if key in body:
                    return str(body[key])
        return None

    def field_errors(self) -> Dict[str, List[str]]:
        """Validation responses (422/409) look like {'email': ['...']}."""
        body = self._json_or_none()
        if not isinstance(body, dict):
            return {}
        return {key: value for key, value in body.items() if isinstance(value, list)}

    def __repr__(self) -> str:
        return f"<ApiResponse {self.method} {self.url} -> {self.status} in {self.elapsed_ms:.0f}ms>"