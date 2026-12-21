"""Collect several failures in one test instead of stopping at the first."""
from typing import Any, List, Optional

import allure

from Utils.Logs.logger import get_logger

logger = get_logger(__name__)


class SoftAssert:
    """Usage::

        with SoftAssert("product fields") as soft:
            soft.equal(response.status, 200, "status code")
            soft.true(body["in_stock"], "product in stock")
    """

    def __init__(self, title: str = "") -> None:
        self._title = title
        self._failures: List[str] = []

    def equal(self, actual: Any, expected: Any, description: str = "") -> None:
        if actual != expected:
            self._fail(f"{description or 'value'}: expected {expected!r} but got {actual!r}")

    def true(self, condition: bool, description: str = "") -> None:
        if not condition:
            self._fail(f"{description or 'condition'}: expected True but got {condition!r}")

    def greater(self, actual: Any, minimum: Any, description: str = "") -> None:
        if not actual > minimum:
            self._fail(f"{description or 'value'}: expected > {minimum!r} but got {actual!r}")

    def _fail(self, message: str) -> None:
        # WARNING, not ERROR: the test has not failed yet. assert_all() raises
        # the AssertionError, and that is what marks the test as failed.
        prefix = f"[{self._title}] " if self._title else ""
        logger.warning("Soft assertion failed - %s%s", prefix, message)
        self._failures.append(message)

    def assert_all(self) -> None:
        """Raise one AssertionError listing every collected failure."""
        if not self._failures:
            return
        count = len(self._failures)
        report = "\n".join(f"  {index}. {failure}" for index, failure in enumerate(self._failures, start=1))
        name = f"soft assertion failures - {self._title}" if self._title else "soft assertion failures"
        allure.attach(report, name=name, attachment_type=allure.attachment_type.TEXT)
        self._failures.clear()
        subject = f" in '{self._title}'" if self._title else ""
        raise AssertionError(f"{count} soft assertion(s) failed{subject}:\n{report}")

    def __enter__(self) -> "SoftAssert":
        return self

    def __exit__(self, exc_type, exc_value, traceback) -> Optional[bool]:
        # Only report when the block itself succeeded, so a real exception is
        # never masked by the soft assertion summary.
        if exc_type is None:
            self.assert_all()
        return False