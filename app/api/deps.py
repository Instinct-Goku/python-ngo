"""Request-scoped database connections and authentication dependencies."""

from collections.abc import Iterator
from typing import Annotated
from uuid import UUID

import jwt
from fastapi import Depends, Header
from psycopg import Connection

from app.database.pool import get_pool
from app.core.config import get_settings
from app.core.exceptions import AppError
from app.core.security import decode_access_token
from app.repositories.users import get_user_by_id


def get_db() -> Iterator[Connection]:
    """Borrow one pooled connection for the request, then return it.

    Autocommit is off. If the request leaves a transaction open, the pool
    rolls it back when the connection is returned.
    """
    with get_pool().connection() as conn:
        yield conn


DbConnection = Annotated[Connection, Depends(get_db)]


def get_current_user(
    authorization: Annotated[str | None, Header()] = None,
    conn: DbConnection = None,
) -> dict:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise AppError("NOT_AUTHENTICATED", "Not authenticated.", 401)
    token = authorization.split(" ", 1)[1].strip()
    if not token:
        raise AppError("NOT_AUTHENTICATED", "Not authenticated.", 401)
    try:
        payload = decode_access_token(token, get_settings())
        subject = payload.get("sub")
        if not isinstance(subject, str):
            raise ValueError
        user_id = UUID(subject)
    except (jwt.InvalidTokenError, ValueError, TypeError):
        raise AppError("INVALID_TOKEN", "Invalid or expired token.", 401)
    user = get_user_by_id(conn, user_id)
    if user is None or not user["is_active"]:
        raise AppError("NOT_AUTHENTICATED", "Not authenticated.", 401)
    return user


CurrentUser = Annotated[dict, Depends(get_current_user)]


def require_admin(user: CurrentUser) -> dict:
    if user["role"] != "ADMIN":
        raise AppError("FORBIDDEN", "Forbidden.", 403)
    return user


def require_client(user: CurrentUser) -> dict:
    if user["role"] != "CLIENT":
        raise AppError("FORBIDDEN", "Forbidden.", 403)
    return user


AdminUser = Annotated[dict, Depends(require_admin)]
ClientUser = Annotated[dict, Depends(require_client)]
