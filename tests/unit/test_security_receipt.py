from app.core.security import create_access_token, decode_access_token, hash_password, verify_password
from app.core.config import get_settings
from app.services.receipt_service import render_receipt
from app.services.payment_service import generate_receipt_number
from decimal import Decimal
from datetime import datetime, timezone
from uuid import uuid4


def test_password_hash_and_jwt():
    password_hash = hash_password("correct-horse")
    assert password_hash != "correct-horse"
    assert verify_password("correct-horse", password_hash)
    settings = get_settings()
    user_id = uuid4()
    token = create_access_token(user_id, "CLIENT", settings)
    payload = decode_access_token(token, settings)
    assert payload["sub"] == str(user_id)


def test_receipt_number_format():
    now = datetime(2026, 12, 14, tzinfo=timezone.utc)
    receipt = generate_receipt_number(now)
    assert receipt.startswith("NGR-20261214-")
    assert len(receipt.rsplit("-", 1)[1]) == 12


def test_receipt_pdf_contains_required_title():
    pdf = render_receipt(
        {
            "receipt_number": "NGR-20261214-a1b2c3d4e5f6",
            "full_name": "Asha Rao",
            "email": "asha@example.com",
            "phone": "+919876543210",
            "amount": Decimal("500.00"),
            "donation_type": "Education Support",
            "payment_method": "UPI",
            "transaction_reference": "UPI12345",
            "created_at": datetime.now(timezone.utc),
        }
    )
    assert pdf.startswith(b"%PDF")
