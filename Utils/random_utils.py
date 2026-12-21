"""Unique value generators. Worker-aware, so parallel runs never collide."""
import os
import uuid


def worker_id() -> str:
    """'gw0' under xdist, 'main' in a serial run."""
    return os.environ.get("PYTEST_XDIST_WORKER", "main")


def unique_email(domain: str = "example.com") -> str:
    """Collision-proof address: worker id plus a uuid fragment."""
    return f"test.{worker_id()}.{uuid.uuid4().hex[:8]}@{domain}"