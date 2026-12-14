from decimal import Decimal

import pytest
from pydantic import ValidationError

from app.schemas.auth import ProfileUpdateRequest, RegisterRequest
from app.schemas.events import EventRequest
from app.schemas.payments import PaymentCreateRequest
from app.schemas.users import UserResponse


def test_register_rejects_role_and_normalizes_email():
    with pytest.raises(ValidationError):
        RegisterRequest(
            full_name="Asha",
            email="Asha@Example.com",
            phone="+919876543210",
            password="correct-horse",
            role="ADMIN",
        )
    body = RegisterRequest(
        full_name="Asha",
        email="Asha@Example.com",
        phone="+919876543210",
        password="correct-horse",
    )
    assert body.email == "asha@example.com"


def test_profile_update_rejects_extra_fields():
    with pytest.raises(ValidationError):
        ProfileUpdateRequest(
            full_name="Asha",
            email="asha@example.com",
            phone="+919876543210",
            role="ADMIN",
        )


def test_user_response_drops_internal_password_hash():
    response = UserResponse.model_validate(
        {
            "id": "3fa85f64-5717-4562-b3fc-2c963f66afa6",
            "full_name": "Asha Rao",
            "email": "asha@example.com",
            "phone": "+919876543210",
            "role": "CLIENT",
            "is_active": True,
            "created_at": "2026-12-14T08:00:00Z",
            "updated_at": "2026-12-14T08:00:00Z",
            "password_hash": "$argon2id$internal-hash",
        }
    )
    assert "password_hash" not in response.model_dump()


def test_payment_amount_is_decimal_and_positive():
    body = PaymentCreateRequest(
        amount=Decimal("500.00"),
        donation_type="Education Support",
        payment_method="UPI",
    )
    assert body.amount == Decimal("500.00")
    with pytest.raises(ValidationError):
        PaymentCreateRequest(
            amount=Decimal("-1"),
            donation_type="Education Support",
            payment_method="UPI",
        )


def test_event_date_validation():
    with pytest.raises(ValidationError):
        EventRequest(
            title="Test",
            description="Test event",
            event_type="Community Program",
            location="Hall",
            start_date="2026-12-20T10:00:00+05:30",
            end_date="2026-12-20T09:00:00+05:30",
            status="DRAFT",
        )
