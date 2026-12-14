"""Authentication request and response models."""

import re
from pydantic import field_validator
from app.schemas.common import ApiModel


def trimmed(value: str) -> str:
    result = value.strip()
    if not result:
        raise ValueError("Value must not be blank.")
    return result


class RegisterRequest(ApiModel):
    full_name: str
    email: str
    phone: str
    password: str

    @field_validator("full_name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        value = trimmed(value)
        if len(value) > 150:
            raise ValueError("full_name must be at most 150 characters.")
        return value

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        value = trimmed(value).lower()
        if len(value) > 255:
            raise ValueError("email must be at most 255 characters.")
        if "@" not in value or "." not in value.rsplit("@", 1)[-1]:
            raise ValueError("Invalid email address.")
        return value

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, value: str) -> str:
        value = trimmed(value)
        if len(value) < 7 or len(value) > 20:
            raise ValueError("phone must be 7 to 20 characters.")
        if not re.fullmatch(r"[0-9+\-() ]+", value):
            raise ValueError("phone contains invalid characters.")
        if sum(char.isdigit() for char in value) < 7:
            raise ValueError("phone must contain at least 7 digits.")
        return value

    @field_validator("password")
    @classmethod
    def validate_password(cls, value: str) -> str:
        if len(value) < 8 or len(value) > 128:
            raise ValueError("password must be 8 to 128 characters.")
        return value


class LoginRequest(ApiModel):
    email: str
    password: str

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        return trimmed(value).lower()


class LoginResponse(ApiModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int


class ProfileUpdateRequest(ApiModel):
    full_name: str
    email: str
    phone: str

    @field_validator("full_name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        value = trimmed(value)
        if len(value) > 150:
            raise ValueError("full_name must be at most 150 characters.")
        return value

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        value = trimmed(value).lower()
        if len(value) > 255:
            raise ValueError("email must be at most 255 characters.")
        if "@" not in value or "." not in value.rsplit("@", 1)[-1]:
            raise ValueError("Invalid email address.")
        return value

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, value: str) -> str:
        value = trimmed(value)
        if len(value) < 7 or len(value) > 20:
            raise ValueError("phone must be 7 to 20 characters.")
        if not re.fullmatch(r"[0-9+\-() ]+", value):
            raise ValueError("phone contains invalid characters.")
        if sum(char.isdigit() for char in value) < 7:
            raise ValueError("phone must contain at least 7 digits.")
        return value


class ChangePasswordRequest(ApiModel):
    current_password: str
    new_password: str

    @field_validator("new_password")
    @classmethod
    def validate_new_password(cls, value: str) -> str:
        if len(value) < 8 or len(value) > 128:
            raise ValueError("new_password must be 8 to 128 characters.")
        return value
