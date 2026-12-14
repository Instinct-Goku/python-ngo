"""Payment and summary-report models."""

from datetime import datetime
from decimal import Decimal, InvalidOperation
from typing import Literal
from uuid import UUID

from pydantic import field_validator

from app.schemas.common import ApiModel

DonationType = Literal[
    "General Donation",
    "Food Distribution",
    "Education Support",
    "Medical Support",
    "Festival Donation",
    "Other",
]
PaymentMethod = Literal["Cash", "UPI", "Bank Transfer", "Cheque", "Other"]


class PaymentCreateRequest(ApiModel):
    amount: Decimal
    donation_type: DonationType
    payment_method: PaymentMethod
    transaction_reference: str | None = None
    remarks: str | None = None

    @field_validator("amount")
    @classmethod
    def validate_amount(cls, value: Decimal) -> Decimal:
        if not value.is_finite():
            raise ValueError("Amount must be a valid decimal.")
        if value <= 0:
            raise ValueError("Amount must be greater than zero.")
        if value.as_tuple().exponent < -2:
            raise ValueError("Amount may have at most two fractional digits.")
        if value > Decimal("9999999999.99"):
            raise ValueError("Amount is too large.")
        return value.quantize(Decimal("0.01"))

    @field_validator("transaction_reference")
    @classmethod
    def normalize_reference(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = value.strip()
        if not value:
            return None
        if len(value) > 150:
            raise ValueError("transaction_reference must be at most 150 characters.")
        return value

    @field_validator("remarks")
    @classmethod
    def normalize_remarks(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = value.strip()
        if not value:
            return None
        if len(value) > 2000:
            raise ValueError("remarks must be at most 2000 characters.")
        return value


class PaymentResponse(ApiModel):
    id: UUID
    receipt_number: str
    user_id: UUID
    amount: str
    donation_type: str
    payment_method: str
    transaction_reference: str | None
    remarks: str | None
    created_at: datetime


class SummaryGroupByType(ApiModel):
    donation_type: str
    count: int
    amount: str


class SummaryGroupByMethod(ApiModel):
    payment_method: str
    count: int
    amount: str


class PaymentSummaryResponse(ApiModel):
    total_count: int
    total_amount: str
    by_donation_type: list[SummaryGroupByType]
    by_payment_method: list[SummaryGroupByMethod]
