"""Admin user routes."""

from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Query

from app.api.deps import AdminUser, DbConnection
from app.schemas.common import Page
from app.schemas.users import UserResponse, UserStatusRequest, UserUpdateRequest
from app.services.user_service import get_user, list_users, set_status, update_user

router = APIRouter(prefix="/users", tags=["users"])


@router.get("", response_model=Page[UserResponse])
def get_users(
    _admin: AdminUser,
    conn: DbConnection,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    role: Literal["ADMIN", "CLIENT"] | None = None,
    is_active: bool | None = None,
    q: str | None = Query(default=None, max_length=100),
) -> dict:
    items, total = list_users(conn, page, page_size, role, is_active, q.strip() if q else None)
    return {"items": items, "page": page, "page_size": page_size, "total": total}


@router.get("/{user_id}", response_model=UserResponse)
def get_user_detail(user_id: UUID, _admin: AdminUser, conn: DbConnection) -> dict:
    return get_user(conn, user_id)


@router.put("/{user_id}", response_model=UserResponse)
def update_user_detail(
    user_id: UUID,
    body: UserUpdateRequest,
    _admin: AdminUser,
    conn: DbConnection,
) -> dict:
    return update_user(conn, user_id, body.model_dump())


@router.patch("/{user_id}/status", response_model=UserResponse)
def update_user_status(
    user_id: UUID,
    body: UserStatusRequest,
    _admin: AdminUser,
    conn: DbConnection,
) -> dict:
    return set_status(conn, user_id, body.is_active)
