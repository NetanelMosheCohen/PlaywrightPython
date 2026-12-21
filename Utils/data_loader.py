"""Loads JSON test data and resolves runtime placeholders.

``{{unique_email}}`` becomes a per-worker unique address, which is what keeps
parallel runs from colliding on the API's "email already exists" rule.
"""
import json
import re
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, List

from Utils.random_utils import unique_email

TEST_DATA_DIR = Path(__file__).resolve().parent.parent / "TestData"
_PLACEHOLDER = re.compile(r"\{\{(\w+)}}")
_RESOLVERS = {"unique_email": unique_email}


@lru_cache(maxsize=None)
def _read(file_name: str) -> str:
    """Raw file text, read from disk once per process.

    Only the *unresolved* text is cached, so every ``load()`` call re-runs the
    substitution and each caller still gets fresh unique values.
    """
    path = TEST_DATA_DIR / file_name
    if not path.exists():
        available = sorted(item.name for item in TEST_DATA_DIR.glob("*.json"))
        raise FileNotFoundError(f"Test data file not found: {path}. Available: {available}")
    return path.read_text(encoding="utf-8")


def _resolve(value: Any) -> Any:
    if isinstance(value, str):
        return _PLACEHOLDER.sub(lambda match: str(_resolver_for(match.group(1))()), value)
    if isinstance(value, dict):
        return {key: _resolve(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_resolve(item) for item in value]
    return value


def _resolver_for(name: str):
    resolver = _RESOLVERS.get(name)
    if resolver is None:
        raise KeyError(f"Unknown placeholder '{{{{{name}}}}}'. Known: {sorted(_RESOLVERS)}")
    return resolver


def load(file_name: str) -> Dict[str, Any]:
    """The whole JSON file, with placeholders resolved."""
    return _resolve(json.loads(_read(file_name)))


def get(file_name: str, *keys: str) -> Any:
    """Drill in by key: ``get("users.json", "register_template")``."""
    data: Any = load(file_name)
    for key in keys:
        if not isinstance(data, dict) or key not in data:
            raise KeyError(f"'{'.'.join(keys)}' not found in {file_name}")
        data = data[key]
    return data


def cases(file_name: str, *keys: str) -> List[Dict[str, Any]]:
    """A list of parametrize cases, each carrying an 'id' for readable output.

    Parametrize data is collected at import time, so a placeholder inside it
    resolves once per worker rather than once per test. That suits the negative
    cases that use it, since they are rejected and create nothing; data that must
    be unique *per test* belongs in a fixture.
    """
    data = get(file_name, *keys)
    if not isinstance(data, list):
        raise TypeError(f"'{'.'.join(keys)}' in {file_name} is not a list of cases")
    if not data:
        raise ValueError(f"'{'.'.join(keys)}' in {file_name} holds no cases")
    return data


def ids(test_cases: List[Dict[str, Any]]) -> List[str]:
    return [case.get("id", str(index)) for index, case in enumerate(test_cases)]