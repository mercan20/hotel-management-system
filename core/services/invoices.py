from __future__ import annotations

from decimal import Decimal
from pathlib import Path

from django.conf import settings
from django.utils import timezone
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas

from core.models import Invoice, InvoiceItem, Reservation, default_due_date


def create_invoice_for_reservation(reservation: Reservation, tax_rate=Decimal("0.07")):
    invoice = reservation.invoice_or_none()
    if invoice:
        return invoice, False

    invoice = Invoice.objects.create(
        reservation=reservation,
        issue_date=timezone.now().date(),
        due_date=default_due_date(),
        status=Invoice.Status.DRAFT,
    )

    nights = max(reservation.nights, 1)
    InvoiceItem.objects.create(
        invoice=invoice,
        description=f"Übernachtungen Zimmer {reservation.room.number}",
        quantity=nights,
        unit_price=reservation.room.price_per_night,
        tax_rate=tax_rate,
    )
    invoice.refresh_from_db()
    return invoice, True


def generate_invoice_pdf(invoice: Invoice, base_url: str | None = None) -> Path:
    output_dir = Path(settings.MEDIA_ROOT) / "invoices"
    output_dir.mkdir(parents=True, exist_ok=True)
    pdf_path = output_dir / f"{invoice.number}.pdf"

    c = canvas.Canvas(str(pdf_path), pagesize=A4)
    width, height = A4
    y = height - 20 * mm

    c.setFont("Helvetica-Bold", 16)
    c.drawString(20 * mm, y, f"Rechnung {invoice.number}")
    y -= 12 * mm

    c.setFont("Helvetica", 10)
    customer = invoice.reservation.customer
    room = invoice.reservation.room
    c.drawString(20 * mm, y, f"Gast: {customer.full_name}")
    y -= 5 * mm
    c.drawString(20 * mm, y, f"Zimmer: {room.number}")
    y -= 5 * mm
    c.drawString(20 * mm, y, f"Ausgestellt am: {invoice.issue_date}")
    y -= 5 * mm
    c.drawString(20 * mm, y, f"Fällig am: {invoice.due_date}")
    y -= 10 * mm

    c.setFont("Helvetica-Bold", 10)
    c.drawString(20 * mm, y, "Position")
    c.drawString(90 * mm, y, "Menge")
    c.drawString(110 * mm, y, "Einzelpreis")
    c.drawString(140 * mm, y, "Netto")
    c.drawString(170 * mm, y, "Steuer")
    y -= 4 * mm
    c.line(20 * mm, y, 190 * mm, y)
    y -= 6 * mm

    c.setFont("Helvetica", 10)
    for item in invoice.items.all():
        if y < 40 * mm:
            c.showPage()
            y = height - 20 * mm
        c.drawString(20 * mm, y, item.description)
        c.drawRightString(100 * mm, y, str(item.quantity))
        c.drawRightString(130 * mm, y, f"{item.unit_price} {invoice.currency}")
        c.drawRightString(160 * mm, y, f"{item.net_amount} {invoice.currency}")
        c.drawRightString(190 * mm, y, f"{item.tax_amount} {invoice.currency}")
        y -= 6 * mm

    y -= 6 * mm
    c.line(120 * mm, y, 190 * mm, y)
    y -= 8 * mm
    c.drawRightString(160 * mm, y, "Netto:")
    c.drawRightString(190 * mm, y, f"{invoice.net_amount} {invoice.currency}")
    y -= 6 * mm
    c.drawRightString(160 * mm, y, "Steuer:")
    c.drawRightString(190 * mm, y, f"{invoice.tax_amount} {invoice.currency}")
    y -= 6 * mm
    c.drawRightString(160 * mm, y, "Gesamt:")
    c.drawRightString(190 * mm, y, f"{invoice.gross_amount} {invoice.currency}")

    c.showPage()
    c.save()

    invoice.pdf_file = f"invoices/{invoice.number}.pdf"
    invoice.save(update_fields=["pdf_file", "updated_at"])
    return pdf_path
