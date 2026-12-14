"""Event request and response models."""

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import field_validator

from app.schemas.common import ApiModel

EventStatus = Literal["DRAFT", "PUBLISHED", "CANCELLED", "COMPLETED"]
EventType = Literal[
    "Community Program",
    "Fundraiser",
    "Volunteer Drive",
    "Awareness Campaign",
    "Festival",
    "Other",
]


class EventRequest(ApiModel):
    title: str
    description: str
    event_type: EventType
    location: str
    start_date: datetime
    end_date: datetime
    status: EventStatus

    @field_validator("title")
    @classmethod
    def validate_title(cls, value: str) -> str:
        value = value.strip()
        if not value or len(value) > 200:
            raise ValueError("title must be 1 to 200 characters.")
        return value

    @field_validator("description")
    @classmethod
    def validate_description(cls, value: str) -> str:
        value = value.strip()
        if not value or len(value) > 10000:
            raise ValueError("description must be 1 to 10000 characters.")
        return value

    @field_validator("location")
    @classmethod
    def validate_location(cls, value: str) -> str:
        value = value.strip()
        if not value or len(value) > 255:
            raise ValueError("location must be 1 to 255 characters.")
        return value

    @field_validator("end_date")
    @classmethod
    def validate_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None:
            raise ValueError("Timezone-aware datetime required.")
        return value

    @field_validator("start_date")
    @classmethod
    def validate_start_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None:
            raise ValueError("Timezone-aware datetime required.")
        return value

    def model_post_init(self, __context: object) -> None:
        if self.end_date < self.start_date:
            raise ValueError("end_date must be greater than or equal to start_date.")


class EventResponse(ApiModel):
    id: UUID
    title: str
    description: str
    event_type: str
    location: str
    start_date: datetime
    end_date: datetime
    status: str
    created_by: UUID
    created_at: datetime
    updated_at: datetime
