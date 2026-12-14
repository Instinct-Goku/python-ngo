"""Event create, update, delete, and visibility use cases."""

from datetime import datetime
from uuid import UUID

import psycopg

from app.core.exceptions import AppError
from app.repositories import events as event_repo


def validate_date_range(start_date: datetime, end_date: datetime) -> None:
    if end_date < start_date:
        raise AppError(
            "VALIDATION_ERROR",
            "end_date must be greater than or equal to start_date.",
            422,
        )


def create_event(conn: psycopg.Connection, created_by: UUID, data: dict) -> dict:
    validate_date_range(data["start_date"], data["end_date"])
    with conn.transaction():
        return event_repo.create_event(conn, created_by, data)


def get_event(conn: psycopg.Connection, event_id: UUID, user: dict) -> dict:
    event = event_repo.get_event(conn, event_id)
    if event is None:
        raise AppError("EVENT_NOT_FOUND", "Event not found.", 404)
    if user["role"] == "CLIENT" and event["status"] == "DRAFT":
        raise AppError("EVENT_NOT_FOUND", "Event not found.", 404)
    return event


def list_events(
    conn: psycopg.Connection,
    page: int,
    page_size: int,
    status_filter: str | None,
    event_type: str | None,
    date_from: datetime | None,
    date_to: datetime | None,
    user: dict,
) -> dict:
    if date_from and date_to and date_from > date_to:
        raise AppError("VALIDATION_ERROR", "date_from must be less than or equal to date_to.", 422)
    if user["role"] == "CLIENT" and status_filter == "DRAFT":
        raise AppError("FORBIDDEN", "Forbidden.", 403)
    items, total = event_repo.list_events(
        conn,
        page,
        page_size,
        status_filter,
        event_type,
        date_from,
        date_to,
        client_only=user["role"] == "CLIENT",
    )
    return {"items": items, "page": page, "page_size": page_size, "total": total}


def list_upcoming(
    conn: psycopg.Connection,
    page: int,
    page_size: int,
    event_type: str | None,
) -> dict:
    items, total = event_repo.list_upcoming(conn, page, page_size, event_type)
    return {"items": items, "page": page, "page_size": page_size, "total": total}


def update_event(conn: psycopg.Connection, event_id: UUID, data: dict) -> dict:
    validate_date_range(data["start_date"], data["end_date"])
    with conn.transaction():
        event = event_repo.update_event(conn, event_id, data)
    if event is None:
        raise AppError("EVENT_NOT_FOUND", "Event not found.", 404)
    return event


def delete_event(conn: psycopg.Connection, event_id: UUID) -> None:
    with conn.transaction():
        deleted = event_repo.delete_event(conn, event_id)
    if not deleted:
        raise AppError("EVENT_NOT_FOUND", "Event not found.", 404)
