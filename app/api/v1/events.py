"""Event routes."""

from datetime import datetime
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Query, Response, status

from app.api.deps import AdminUser, CurrentUser, DbConnection
from app.core.exceptions import AppError
from app.schemas.common import Page
from app.schemas.events import EventRequest, EventResponse
from app.services.event_service import (
    create_event,
    delete_event,
    get_event,
    list_events,
    list_upcoming,
    update_event,
)

router = APIRouter(prefix="/events", tags=["events"])

EventStatus = Literal["DRAFT", "PUBLISHED", "CANCELLED", "COMPLETED"]
EventType = Literal[
    "Community Program",
    "Fundraiser",
    "Volunteer Drive",
    "Awareness Campaign",
    "Festival",
    "Other",
]


@router.post("", response_model=EventResponse, status_code=201)
def create_event_route(
    body: EventRequest,
    admin: AdminUser,
    conn: DbConnection,
) -> dict:
    return create_event(conn, admin["id"], body.model_dump())


@router.get("/upcoming", response_model=Page[EventResponse])
def get_upcoming_events(
    _user: CurrentUser,
    conn: DbConnection,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    event_type: EventType | None = None,
    status: EventStatus | None = None,
) -> dict:
    if status is not None:
        raise AppError(
            "VALIDATION_ERROR",
            "status is not allowed on upcoming events.",
            422,
        )
    return list_upcoming(conn, page, page_size, event_type)


@router.get("", response_model=Page[EventResponse])
def get_events(
    user: CurrentUser,
    conn: DbConnection,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    status: EventStatus | None = None,
    event_type: EventType | None = None,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
) -> dict:
    return list_events(
        conn,
        page,
        page_size,
        status,
        event_type,
        date_from,
        date_to,
        user,
    )


@router.get("/{event_id}", response_model=EventResponse)
def get_event_detail(
    event_id: UUID,
    user: CurrentUser,
    conn: DbConnection,
) -> dict:
    return get_event(conn, event_id, user)


@router.put("/{event_id}", response_model=EventResponse)
def update_event_route(
    event_id: UUID,
    body: EventRequest,
    _admin: AdminUser,
    conn: DbConnection,
) -> dict:
    return update_event(conn, event_id, body.model_dump())


@router.delete("/{event_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_event_route(
    event_id: UUID,
    _admin: AdminUser,
    conn: DbConnection,
) -> Response:
    delete_event(conn, event_id)
    return Response(status_code=204)
