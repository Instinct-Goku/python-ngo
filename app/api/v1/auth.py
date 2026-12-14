"""Authentication routes."""

from fastapi import APIRouter, status

from app.api.deps import CurrentUser, DbConnection
from app.schemas.auth import (
    ChangePasswordRequest,
    LoginRequest,
    LoginResponse,
    ProfileUpdateRequest,
    RegisterRequest,
)
from app.schemas.users import UserResponse
from app.services.auth_service import change_password, login, register, update_profile

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def register_user(body: RegisterRequest, conn: DbConnection) -> dict:
    return register(conn, body.model_dump())


@router.post("/login", response_model=LoginResponse)
def login_user(body: LoginRequest, conn: DbConnection) -> dict:
    return login(conn, body.email, body.password)


@router.get("/me", response_model=UserResponse)
def get_me(user: CurrentUser) -> dict:
    return user


@router.put("/me", response_model=UserResponse)
def put_me(body: ProfileUpdateRequest, user: CurrentUser, conn: DbConnection) -> dict:
    return update_profile(conn, user["id"], body.model_dump())


@router.post("/change-password")
def change_user_password(
    body: ChangePasswordRequest,
    user: CurrentUser,
    conn: DbConnection,
) -> dict:
    return change_password(
        conn,
        user,
        body.current_password,
        body.new_password,
    )
