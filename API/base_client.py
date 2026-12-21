"""Base class for every API client.

Wraps Playwright's APIRequestContext: logs each call, optionally retries safe
requests, sanitizes Allure attachments and returns an ApiResponse.
"""
import json
import re
import time
from typing import Any, Dict, Optional

from playwright.sync_api import APIRequestContext
from playwright.sync_api import Error as PlaywrightError

from API.api_response import ApiResponse
from Utils.Logs.logger import get_logger
from Utils.Reports import allure_helpers

logger = get_logger(__name__)

RETRYABLE_HINTS = (
    "socket disconnected",
    "ECONNRESET",
    "ECONNREFUSED",
    "ETIMEDOUT",
    "EAI_AGAIN",
    "network",
)

#: Status codes that are a standard "transient, back off and retry" signal.
#: Deliberately excludes 500/502/504: in a test suite a generic server error is
#: usually the defect under test, and retrying it would mask a real failure.
RETRYABLE_STATUSES = frozenset({429, 503})

#: HTTP methods that are safe to retry after transient statuses or transport
#: errors. POST is excluded because the server may have completed it already.
IDEMPOTENT_METHODS = frozenset({"GET", "HEAD", "OPTIONS", "PUT", "DELETE"})

_SENSITIVE_FIELDS = ("password", "accesstoken", "refreshtoken", "authorization", "apikey", "clientsecret")
_SENSITIVE_TEXT_PATTERN = re.compile(
    r"""(?ix)(["']?(?:password|access[_-]?token|refresh[_-]?token|api[_-]?key|client[_-]?secret)["']?\s*[:=]\s*)"""
    r"""(?:"[^"]*"|'[^']*'|[^\s,;&}]+)"""
)
_AUTHORIZATION_TEXT_PATTERN = re.compile(
    r"""(?ix)(["']?authorization["']?\s*[:=]\s*)"""
    r"""(?:"[^"]*"|'[^']*'|bearer\s+[^\s,;&}]+|[^\s,;&}]+)"""
)


def _is_sensitive_field(name: Any) -> bool:
    normalized = re.sub(r"[^a-z0-9]", "", str(name).casefold())
    return any(field in normalized for field in _SENSITIVE_FIELDS)


def sanitize(value: Any) -> Any:
    """Redact credential-like fields in structured or textual report data."""
    if isinstance(value, dict):
        return {
            key: "***" if _is_sensitive_field(key) else sanitize(item)
            for key, item in value.items()
        }
    if isinstance(value, (list, tuple)):
        return [sanitize(item) for item in value]
    if isinstance(value, str):
        if value.lstrip().startswith(("{", "[")):
            try:
                return sanitize(json.loads(value))
            except json.JSONDecodeError:
                pass
        value = _AUTHORIZATION_TEXT_PATTERN.sub(r'\1"***"', value)
        return _SENSITIVE_TEXT_PATTERN.sub(r'\1"***"', value)
    return value


class ApiRequestError(RuntimeError):
    """A transport error prevented a complete response; server outcome may be unknown.

    Deliberately not an AssertionError: an infrastructure problem is not a failed
    expectation, and the Allure categories classify the two differently.
    """


class BaseApiClient:
    #: Resource prefix, e.g. "/products".
    resource: str = ""

    def __init__(self, request_context: APIRequestContext, retries: int = 0, retry_delay: float = 1.0):
        if retries < 0:
            raise ValueError("retries must be non-negative")
        if retry_delay < 0:
            raise ValueError("retry_delay must be non-negative")
        self._request = request_context
        self._retries = retries
        self._retry_delay = retry_delay

    def get(self, path: str = "", **kwargs) -> ApiResponse:
        return self._send("GET", path, **kwargs)

    def post(self, path: str = "", **kwargs) -> ApiResponse:
        return self._send("POST", path, **kwargs)

    def put(self, path: str = "", **kwargs) -> ApiResponse:
        return self._send("PUT", path, **kwargs)

    def patch(self, path: str = "", **kwargs) -> ApiResponse:
        return self._send("PATCH", path, **kwargs)

    def delete(self, path: str = "", **kwargs) -> ApiResponse:
        return self._send("DELETE", path, **kwargs)

    def _url(self, path: str) -> str:
        """Join the resource prefix with a sub-path.

        The request context carries the base URL, so these stay relative:
        ``resource="/users"`` plus ``path="/login"`` gives ``/users/login``.
        """
        if not path:
            return self.resource or "/"
        suffix = path if path.startswith("/") else f"/{path}"
        return f"{self.resource}{suffix}"

    def _send(
        self,
        method: str,
        path: str,
        data: Optional[Any] = None,
        params: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None,
        **kwargs,
    ) -> ApiResponse:
        url = self._url(path)
        options: Dict[str, Any] = dict(kwargs)
        if data is not None:
            options["data"] = data
        if params is not None:
            options["params"] = {key: value for key, value in params.items() if value is not None}
        if headers is not None:
            options["headers"] = headers

        logger.info("%s %s %s", method, sanitize(url), sanitize(options.get("params") or ""))
        if data is not None:
            logger.debug("Request body: %s", self._as_text(sanitize(data)))

        response = self._execute(method, url, options)
        self._report(method, url, options, response)
        return response

    def _execute(self, method: str, url: str, options: Dict[str, Any]) -> ApiResponse:
        """Retry transient failures only when opted in and the method is idempotent."""
        last_error: Optional[Exception] = None
        safe_url = sanitize(url)
        for attempt in range(1, self._retries + 2):
            started = time.perf_counter()
            try:
                raw = self._request.fetch(url, method=method, **options)
                elapsed_ms = (time.perf_counter() - started) * 1000
                logger.info("%s %s -> %s in %.0f ms", method, safe_url, raw.status, elapsed_ms)
                response = ApiResponse(raw, method, url, elapsed_ms)
                if self._should_retry_status(method, raw.status) and attempt <= self._retries:
                    logger.warning(
                        "%s %s -> %s (attempt %s/%s): transient status - retrying",
                        method, safe_url, raw.status, attempt, self._retries + 1,
                    )
                    time.sleep(self._retry_delay * attempt)
                    continue
                return response
            except PlaywrightError as error:
                last_error = error
                if (
                    attempt > self._retries
                    or method.upper() not in IDEMPOTENT_METHODS
                    or not self._is_retryable(error)
                ):
                    break
                logger.warning(
                    "%s %s failed (attempt %s/%s): %s - retrying",
                    method, safe_url, attempt, self._retries + 1, sanitize(str(error)),
                )
                time.sleep(self._retry_delay * attempt)
        raise ApiRequestError(
            f"{method} {safe_url} failed after {self._retries + 1} attempt(s): {sanitize(str(last_error))}"
        )

    @staticmethod
    def _should_retry_status(method: str, status: int) -> bool:
        """429/503 are safe to retry, but only for idempotent methods: retrying
        a POST on a status code could create a duplicate resource."""
        return method.upper() in IDEMPOTENT_METHODS and status in RETRYABLE_STATUSES

    @staticmethod
    def _is_retryable(error: Exception) -> bool:
        text = str(error).lower()
        return any(hint.lower() in text for hint in RETRYABLE_HINTS)

    @staticmethod
    def _as_text(payload: Any) -> str:
        if isinstance(payload, (dict, list)):
            try:
                return json.dumps(payload, ensure_ascii=False)
            except (TypeError, ValueError):
                return str(payload)
        return str(payload)

    def _report(self, method: str, url: str, options: Dict[str, Any], response: ApiResponse) -> None:
        """Attach the request/response pair to Allure. Best-effort by design:
        reporting a passing call must never raise and turn it into a failure."""
        try:
            request_part = {
                "method": method,
                "url": url,
                "params": options.get("params"),
                "body": options.get("data"),
            }
            allure_helpers.attach_json(
                sanitize(request_part),
                sanitize(f"request {method} {url}"),
            )
            try:
                body = response.json()
            except AssertionError:
                # Not JSON (HTML error page, PDF download, empty body ...).
                body = response.text()[:2000]
            allure_helpers.attach_json(
                sanitize({"status": response.status, "elapsed_ms": round(response.elapsed_ms), "body": body}),
                sanitize(f"response {response.status} {url}"),
            )
        except Exception as error:  # noqa: BLE001 - reporting must not fail a test
            logger.warning("Could not attach API exchange for %s %s: %s", method, url, error)