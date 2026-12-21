"""Models for /users/register, /users/login and /users/me."""
from typing import Optional

from pydantic import BaseModel, ConfigDict


class Address(BaseModel):
    model_config = ConfigDict(extra="forbid")

    street: str
    house_number: Optional[str] = None
    city: str
    state: str
    country: str
    postal_code: str


class RegisterRequest(BaseModel):
    """Payload for POST /users/register.

    Note: the API rejects passwords found in known data leaks, so test data must
    use an uncommon password.
    """

    model_config = ConfigDict(extra="forbid")

    first_name: str
    last_name: str
    address: Address
    phone: str
    dob: str
    email: str
    password: str


class RegisteredUser(BaseModel):
    """201 response of POST /users/register."""

    model_config = ConfigDict(extra="forbid")

    id: str
    first_name: str
    last_name: str
    phone: Optional[str] = None
    dob: Optional[str] = None
    email: str
    created_at: str
    address: Optional[Address] = None


class UserProfile(BaseModel):
    """200 response of GET /users/me."""

    model_config = ConfigDict(extra="forbid")

    id: str
    provider: Optional[str] = None
    first_name: str
    last_name: str
    phone: Optional[str] = None
    dob: Optional[str] = None
    email: str
    totp_enabled: Optional[bool] = None
    created_at: Optional[str] = None
    address: Optional[Address] = None


class AuthToken(BaseModel):
    """200 response of POST /users/login and GET /users/refresh."""

    model_config = ConfigDict(extra="forbid")

    access_token: str
    token_type: str
    expires_in: int