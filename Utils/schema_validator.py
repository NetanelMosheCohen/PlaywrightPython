"""JSON-Schema validation, backed by the standard ``jsonschema`` library.

The schema files in ``TestData/Schemas`` declare draft 2020-12, so validation
uses ``Draft202012Validator`` to honour that contract in full — including the
keywords a hand-written subset would have silently rejected. ``validate`` and
``validate_each`` keep their original signatures and still raise ``SchemaError``
(an ``AssertionError``), so the contract tests and Allure failure categories are
unaffected.
"""
from typing import Any, Dict, List

from jsonschema import Draft202012Validator
from jsonschema.exceptions import SchemaError as JsonSchemaDefinitionError
from jsonschema.exceptions import ValidationError


class SchemaError(AssertionError):
    """Raised when a payload does not satisfy the schema."""


def _validator(schema: Dict[str, Any]) -> Draft202012Validator:
    """Build a validator, surfacing a malformed *schema* as a SchemaError.

    A broken schema is a test-asset defect, not a product defect; raising the
    project's own error keeps it in the same failure bucket as a bad payload.
    """
    try:
        Draft202012Validator.check_schema(schema)
    except JsonSchemaDefinitionError as error:
        raise SchemaError(f"invalid JSON schema: {error.message}") from error
    return Draft202012Validator(schema)


def _format_error(error: ValidationError, root: str) -> str:
    """Readable one-line message: location + what failed."""
    location = root + "".join(f"[{part!r}]" if isinstance(part, int) else f".{part}" for part in error.absolute_path)
    return f"{location}: {error.message}"


def _validate(instance: Any, validator: Draft202012Validator, root: str) -> None:
    errors = sorted(validator.iter_errors(instance), key=lambda error: list(error.absolute_path))
    if errors:
        report = "\n".join(f"  - {_format_error(error, root)}" for error in errors)
        raise SchemaError(f"{len(errors)} schema violation(s):\n{report}")


def validate(instance: Any, schema: Dict[str, Any], path: str = "$") -> None:
    """Validate ``instance`` against ``schema`` or raise SchemaError.

    Reports every violation at once rather than stopping at the first, which
    makes a contract break far quicker to diagnose.
    """
    _validate(instance, _validator(schema), path)


def validate_each(instances: List[Any], schema: Dict[str, Any]) -> None:
    """Validate every element of a list against the same schema."""
    validator = _validator(schema)
    for index, instance in enumerate(instances):
        _validate(instance, validator, f"$[{index}]")