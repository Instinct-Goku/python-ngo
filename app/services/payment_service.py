"""Donation submit, lists, and summary use cases."""

from datetime import datetime
from decimal import Decimal
from uuid import UUID, uuid4

import psycopg

from app.core.exceptions import AppError
from app.repositories import payments as payment_repo


def money(value: object) -> str:
    return format(Decimal(str(value)), ".2f")


def payment_response(row: dict) -> dict:
    return {**row, "amount": money(row["amount"])}


def generate_receipt_number(created_at: datetime | None = None) -> str:
    from datetime import timezone
    now = created_at or datetime.now(timezone.utc)
    return f"NGR-{now.strftime('%Y%m%d')}-{uuid4().hex[:12]}"


def create_payment(conn: psycopg.Connection, user_id: UUID, data: dict) -> dict:
    for _ in range(5):
        receipt_number = generate_receipt_number()
        try:
            with conn.transaction():
                row = payment_repo.create_payment(conn, user_id, receipt_number, data)
            return payment_response(row)
        except psycopg.errors.UniqueViolation:
            continue
    raise AppError("INTERNAL_ERROR", "Receipt number generation failed.", 500)


def list_payments(
    conn: psycopg.Connection,
    page: int,
    page_size: int,
    donation_type: str | None,
    payment_method: str | None,
    date_from: datetime | None,
    date_to: datetime | None,
    user_id: UUID | None,
    owner_id: UUID | None = None,
) -> dict:
    if date_from and date_to and date_from > date_to:
        raise AppError(
            "VALIDATION_ERROR",
            "date_from must be less than or equal to date_to.",
            422,
        )
    items, total = payment_repo.list_payments(
        conn, page, page_size, donation_type, payment_method,
        date_from, date_to, user_id, owner_id,
    )
    return {
        "items": [payment_response(item) for item in items],
        "page": page,
        "page_size": page_size,
        "total": total,
    }


def get_visible_payment(conn: psycopg.Connection, payment_id: UUID, user: dict) -> dict:
    row = payment_repo.get_payment(conn, payment_id)
    if row is None or (user["role"] == "CLIENT" and row["user_id"] != user["id"]):
        raise AppError("PAYMENT_NOT_FOUND", "Payment not found.", 404)
    return payment_response(row)


def get_summary(
    conn: psycopg.Connection,
    donation_type: str | None,
    payment_method: str | None,
    date_from: datetime | None,
    date_to: datetime | None,
    user_id: UUID | None,
) -> dict:
    if date_from and date_to and date_from > date_to:
        raise AppError(
            "VALIDATION_ERROR",
            "date_from must be less than or equal to date_to.",
            422,
        )
    result = payment_repo.get_summary(
        conn, donation_type, payment_method, date_from, date_to, user_id
    )
    total = result["total"]
    return {
        "total_count": total["total_count"],
        "total_amount": money(total["total_amount"]),
        "by_donation_type": [
            {
                "donation_type": row["donation_type"],
                "count": row["count"],
                "amount": money(row["amount"]),
            }
            for row in result["by_type"]
        ],
        "by_payment_method": [
            {
                "payment_method": row["payment_method"],
                "count": row["count"],
                "amount": money(row["amount"]),
            }
            for row in result["by_method"]
        ],
    }
