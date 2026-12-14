"""Admin user management use cases."""

from uuid import UUID

import psycopg

from app.core.exceptions import AppError
from app.repositories import users as user_repo


def list_users(
    conn: psycopg.Connection,
    page: int,
    page_size: int,
    role: str | None,
    is_active: bool | None,
    q: str | None,
) -> tuple[list[dict], int]:
    return user_repo.list_users(conn, page, page_size, role, is_active, q)


def get_user(conn: psycopg.Connection, user_id: UUID) -> dict:
    user = user_repo.get_user_by_id(conn, user_id)
    if user is None:
        raise AppError("USER_NOT_FOUND", "User not found.", 404)
    return user


def update_user(conn: psycopg.Connection, user_id: UUID, data: dict) -> dict:
    try:
        with conn.transaction():
            updated = user_repo.update_user_profile(conn, user_id, data)
    except psycopg.errors.UniqueViolation as exc:
        raise AppError("EMAIL_ALREADY_REGISTERED", "Email is already registered.", 409) from exc
    if updated is None:
        raise AppError("USER_NOT_FOUND", "User not found.", 404)
    return updated


def set_status(conn: psycopg.Connection, user_id: UUID, is_active: bool) -> dict:
    with conn.transaction():
        user = user_repo.get_user_by_id(conn, user_id)
        if user is None:
            raise AppError("USER_NOT_FOUND", "User not found.", 404)
        if user["role"] == "ADMIN" and not is_active:
            if user["is_active"] and user_repo.count_active_admins(conn) <= 1:
                raise AppError(
                    "LAST_ADMIN",
                    "Cannot deactivate the last active admin.",
                    409,
                )
        updated = user_repo.set_user_status(conn, user_id, is_active)
    return updated
