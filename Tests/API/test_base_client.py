import logging

import pytest
from playwright.sync_api import Error as PlaywrightError

from API.base_client import ApiRequestError, BaseApiClient, sanitize
from Utils.Logs.logger import SecretMaskingFilter


class FakeResponse:
    status = 200
    status_text = "OK"

    @staticmethod
    def json():
        return {"ok": True}

    @staticmethod
    def text():
        return '{"ok": true}'


class FakeRequestContext:
    def __init__(self, failures=0):
        self.failures = failures
        self.methods = []

    def fetch(self, url, method, **kwargs):
        self.methods.append(method)
        if len(self.methods) <= self.failures:
            raise PlaywrightError("socket disconnected")
        return FakeResponse()


def test_network_errors_are_not_retried_by_default():
    request = FakeRequestContext(failures=1)
    client = BaseApiClient(request, retry_delay=0)

    with pytest.raises(ApiRequestError):
        client._execute("GET", "/items", {})

    assert request.methods == ["GET"]


def test_network_retries_can_be_enabled_for_get():
    request = FakeRequestContext(failures=1)
    client = BaseApiClient(request, retries=1, retry_delay=0)

    response = client._execute("GET", "/items", {})

    assert response.status == 200
    assert request.methods == ["GET", "GET"]


def test_network_errors_do_not_retry_post_even_when_enabled():
    request = FakeRequestContext(failures=1)
    client = BaseApiClient(request, retries=2, retry_delay=0)

    with pytest.raises(ApiRequestError):
        client._execute("POST", "/users/register", {})

    assert request.methods == ["POST"]


@pytest.mark.parametrize(
    ("options", "error"),
    [
        ({"retries": -1}, "retries must be non-negative"),
        ({"retry_delay": -0.1}, "retry_delay must be non-negative"),
    ],
)
def test_retry_configuration_rejects_negative_values(options, error):
    with pytest.raises(ValueError, match=error):
        BaseApiClient(FakeRequestContext(), **options)


def test_patch_sends_a_patch_request():
    request = FakeRequestContext()
    client = BaseApiClient(request)

    response = client.patch("/items/1", data={"name": "updated"})

    assert response.status == 200
    assert request.methods == ["PATCH"]


def test_sanitize_redacts_nested_credentials_and_text():
    sanitized = sanitize({
        "password": "password-value",
        "profile": {
            "access_token": "access-value",
            "refresh-token": "refresh-value",
            "Authorization": "Bearer auth-value",
            "api_key": "api-value",
            "client_secret": "client-value",
            "name": "visible",
        },
    })

    assert sanitized == {
        "password": "***",
        "profile": {
            "access_token": "***",
            "refresh-token": "***",
            "Authorization": "***",
            "api_key": "***",
            "client_secret": "***",
            "name": "visible",
        },
    }

    sanitized_text = sanitize("Authorization: Bearer auth-value; password=secret-value")
    assert "auth-value" not in sanitized_text
    assert "secret-value" not in sanitized_text


def test_log_filter_masks_credentials_that_can_be_attached_to_allure():
    secrets = (
        "password-value",
        "access-value",
        "refresh-value",
        "auth-value",
        "api-value",
        "client-value",
    )
    record = logging.LogRecord(
        "test",
        logging.INFO,
        __file__,
        1,
        (
            '{"password":"password-value","access_token":"access-value",'
            '"refresh_token":"refresh-value","authorization":"Bearer auth-value",'
            '"api_key":"api-value","client_secret":"client-value"}'
        ),
        (),
        None,
    )

    SecretMaskingFilter().filter(record)

    assert all(secret not in record.getMessage() for secret in secrets)


def test_log_filter_masks_repr_and_query_string_credentials():
    message = "{'api_key': 'api-value', 'refresh_token': 'refresh-value'} ?client_secret=query-value"
    record = logging.LogRecord("test", logging.INFO, __file__, 1, message, (), None)

    SecretMaskingFilter().filter(record)

    assert "api-value" not in record.getMessage()
    assert "refresh-value" not in record.getMessage()
    assert "query-value" not in record.getMessage()
