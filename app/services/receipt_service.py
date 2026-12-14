"""On-demand donation acknowledgment PDF."""

from datetime import datetime, timezone
from decimal import Decimal
from io import BytesIO
from zoneinfo import ZoneInfo

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

from app.core.config import get_settings

ACKNOWLEDGMENT = (
    "This Donation Acknowledgment Receipt confirms that the NGO has recorded "
    "the donor’s declared contribution in its records. It is not proof of "
    "independent verification by a bank, UPI provider, or payment gateway."
)


def render_receipt(payment: dict) -> bytes:
    settings = get_settings()
    display_zone = ZoneInfo(settings.display_timezone)
    donation_at = payment["created_at"].astimezone(display_zone)
    generated_at = datetime.now(timezone.utc).astimezone(display_zone)
    buffer = BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=A4)
    width, height = A4
    y = height - 60

    pdf.setFont("Helvetica-Bold", 16)
    pdf.drawCentredString(width / 2, y, settings.ngo_name)
    y -= 35
    pdf.setFont("Helvetica-Bold", 14)
    pdf.drawCentredString(width / 2, y, "Donation Acknowledgment Receipt")
    y -= 40

    pdf.setFont("Helvetica", 11)
    lines = [
        f"Receipt number: {payment['receipt_number']}",
        f"Donor full name: {payment['full_name']}",
        f"Donor email: {payment['email']}",
        f"Donor phone: {payment['phone']}",
        f"Amount: {Decimal(payment['amount']).quantize(Decimal('0.01'))}",
        f"Donation category: {payment['donation_type']}",
        f"Payment method: {payment['payment_method']}",
        f"Transaction reference: {payment['transaction_reference'] or '—'}",
        f"Donation date: {donation_at.isoformat()} ({settings.display_timezone})",
        f"Generated at: {generated_at.isoformat()} ({settings.display_timezone})",
    ]
    for line in lines:
        pdf.drawString(60, y, line)
        y -= 24

    y -= 10
    pdf.setFont("Helvetica-Bold", 10)
    pdf.drawString(60, y, "Acknowledgment")
    y -= 18
    pdf.setFont("Helvetica", 9)
    words = ACKNOWLEDGMENT.split()
    line = ""
    for word in words:
        candidate = f"{line} {word}".strip()
        if pdf.stringWidth(candidate, "Helvetica", 9) > width - 120:
            pdf.drawString(60, y, line)
            y -= 14
            line = word
        else:
            line = candidate
    if line:
        pdf.drawString(60, y, line)
    pdf.showPage()
    pdf.save()
    return buffer.getvalue()
