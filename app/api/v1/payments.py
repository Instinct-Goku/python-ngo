"""Donation routes and receipt download."""

from datetime import datetime
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Query
from fastapi.responses import Response

from app.api.deps import AdminUser, ClientUser, CurrentUser, DbConnection
from app.core.exceptions import AppError
from app.repositories.payments import get_payment_receipt_data
from app.schemas.common import Page
from app.schemas.payments import (
    PaymentCreateRequest,
    PaymentResponse,
    PaymentSummaryResponse,
)
from app.services.payment_service import (
    create_payment,
    get_summary,
    get_visible_payment,
    list_payments,
)
from app.services.receipt_service import render_receipt

router = APIRouter(prefix="/payments", tags=["payments"])


@router.post("", response_model=PaymentResponse, status_code=201)
def create_donation(
    body: PaymentCreateRequest,
    user: CurrentUser,
    conn: DbConnection,
) -> dict:
    if user["role"] != "CLIENT":
        raise AppError("FORBIDDEN", "Forbidden.", 403)
    return create_payment(conn, user["id"], body.model_dump())


@router.get("/my", response_model=Page[PaymentResponse])
def get_my_payments(
    user: CurrentUser,
    conn: DbConnection,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    donation_type: Literal[
        "General Donation",
        "Food Distribution",
        "Education Support",
        "Medical Support",
        "Festival Donation",
        "Other",
    ] | None = None,
    payment_method: Literal["Cash", "UPI", "Bank Transfer", "Cheque", "Other"] | None = None,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
) -> dict:
    if user["role"] != "CLIENT":
        raise AppError("FORBIDDEN", "Forbidden.", 403)
    return list_payments(
        conn,
        page,
        page_size,
        donation_type,
        payment_method,
        date_from,
        date_to,
        user_id=None,
        owner_id=user["id"],
    )


@router.get("/reports/summary", response_model=PaymentSummaryResponse)
def get_payment_summary(
    _admin: AdminUser,
    conn: DbConnection,
    donation_type: Literal[
        "General Donation",
        "Food Distribution",
        "Education Support",
        "Medical Support",
        "Festival Donation",
        "Other",
    ] | None = None,
    payment_method: Literal["Cash", "UPI", "Bank Transfer", "Cheque", "Other"] | None = None,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
    user_id: UUID | None = None,
) -> dict:
    return get_summary(
        conn,
        donation_type,
        payment_method,
        date_from,
        date_to,
        user_id,
    )


@router.get("", response_model=Page[PaymentResponse])
def get_all_payments(
    _admin: AdminUser,
    conn: DbConnection,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    donation_type: Literal[
        "General Donation",
        "Food Distribution",
        "Education Support",
        "Medical Support",
        "Festival Donation",
        "Other",
    ] | None = None,
    payment_method: Literal["Cash", "UPI", "Bank Transfer", "Cheque", "Other"] | None = None,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
    user_id: UUID | None = None,
) -> dict:
    return list_payments(
        conn,
        page,
        page_size,
        donation_type,
        payment_method,
        date_from,
        date_to,
        user_id,
    )


@router.get("/{payment_id}", response_model=PaymentResponse)
def get_payment_detail(
    payment_id: UUID,
    user: CurrentUser,
    conn: DbConnection,
) -> dict:
    return get_visible_payment(conn, payment_id, user)


@router.get("/{payment_id}/receipt")
def get_payment_receipt(
    payment_id: UUID,
    user: CurrentUser,
    conn: DbConnection,
) -> Response:
    row = get_visible_payment(conn, payment_id, user)
    receipt_row = get_payment_receipt_data(conn, payment_id)
    if receipt_row is None:
        raise AppError("PAYMENT_NOT_FOUND", "Payment not found.", 404)
    pdf = render_receipt(receipt_row)
    return Response(
        content=pdf,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="{receipt_row["receipt_number"]}.pdf"',
        },
    )
