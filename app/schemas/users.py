"""User response and admin update models."""

from datetime import datetime
from uuid import UUID

from pydantic import ConfigDict

from app.schemas.auth import ProfileUpdateRequest
from app.schemas.common import ApiModel


class UserResponse(ApiModel):
    model_config = ConfigDict(extra="ignore")

    id: UUID
    full_name: str
    email: str
    phone: str
    role: str
    is_active: bool
    created_at: datetime
    updated_at: datetime


class UserUpdateRequest(ProfileUpdateRequest):
    pass


class UserStatusRequest(ApiModel):
    is_active: bool
