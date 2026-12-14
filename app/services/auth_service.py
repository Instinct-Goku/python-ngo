"""Authentication and profile use cases."""

import logging
from uuid import UUID

from app.utils.logging import configure_logging
import psycopg
from argon2.exceptions import VerifyMismatchError

from app.core.config import get_settings
from app.core.exceptions import AppError
from app.core.security import create_access_token, hash_password, verify_password
from app.repositories import users as user_repo

logger = logging.getLogger("app")


def register(conn: psycopg.Connection, data: dict) -> dict:
    password_hash = hash_password(data["password"])
    logger.info("Registering new user with email: %s", data["email"])
    logger.info("Password hash: %s", password_hash)
    try:
        with conn.transaction():
            return user_repo.create_user(conn, {**data, "password_hash": password_hash})
    except psycopg.errors.UniqueViolation as exc:
        raise AppError("EMAIL_ALREADY_REGISTERED", "Email is already registered.", 409) from exc


def login(conn: psycopg.Connection, email: str, password: str) -> dict:
    user = user_repo.get_user_by_email(conn, email)
    generic = AppError("INVALID_CREDENTIALS", "Invalid email or password.", 401)
    if user is None or not user["is_active"]:
        raise generic
    if not verify_password(password, user["password_hash"]):
        raise generic
    settings = get_settings()
    token = create_access_token(user["id"], user["role"], settings)
    logger.info("User logged in with email: %s", email)
    return {
        "access_token": token,
        "token_type": "bearer",
        "expires_in": settings.jwt_expire_minutes * 60,
    }


def update_profile(conn: psycopg.Connection, user_id: UUID, data: dict) -> dict:
    try:
        with conn.transaction():
            updated = user_repo.update_user_profile(conn, user_id, data)
    except psycopg.errors.UniqueViolation as exc:
        raise AppError("EMAIL_ALREADY_REGISTERED", "Email is already registered.", 409) from exc
    if updated is None:
        raise AppError("USER_NOT_FOUND", "User not found.", 404)
    return updated


def change_password(conn: psycopg.Connection, user: dict, current_password: str, new_password: str) -> dict:
    if not verify_password(current_password, user["password_hash"]):
        raise AppError("CURRENT_PASSWORD_INVALID", "Current password is invalid.", 400)
    if current_password == new_password:
        raise AppError(
            "VALIDATION_ERROR",
            "New password must differ from current password.",
            422,
        )
    password_hash = hash_password(new_password)
    with conn.transaction():
        conn.execute(
            "UPDATE users SET password_hash = %s WHERE id = %s",
            (password_hash, user["id"]),
        )
    return {"message": "Password updated."}


def bootstrap_admin(conn: psycopg.Connection) -> None:
    settings = get_settings()
    if not settings.admin_bootstrap_email or not settings.admin_bootstrap_password:
        return
    existing_admin = conn.execute(
        "SELECT id FROM users WHERE role = 'ADMIN' LIMIT 1"
    ).fetchone()
    if existing_admin:
        return
    email = settings.admin_bootstrap_email.strip().lower()
    password_hash = hash_password(settings.admin_bootstrap_password)
    try:
        with conn.transaction():
            conn.execute(
                """
                INSERT INTO users (full_name, email, phone, password_hash, role)
                VALUES ('Administrator', %s, '0000000000', %s, 'ADMIN')
                """,
                (email, password_hash),
            )
    except psycopg.errors.UniqueViolation:
        conn.rollback()
