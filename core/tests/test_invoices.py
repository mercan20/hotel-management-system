from datetime import date, timedelta

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.test import TestCase
from django.urls import reverse

from core.models import Customer, Reservation, Room
from core.services.invoices import create_invoice_for_reservation


class InvoiceWorkflowTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="invoice-user",
            password="pass12345",
            is_staff=True,
        )
        perms = Permission.objects.filter(codename__in=["can_manage_reservations", "can_manage_invoices"])
        self.user.user_permissions.add(*perms)
        self.client.force_login(self.user)
        self.room = Room.objects.create(
            number="20",
            category=Room.Category.DOUBLE,
            price_per_night=150,
            status=Room.Status.ACTIVE,
        )
        self.customer = Customer.objects.create(full_name="Invoice Tester", phone_number="+4999")
        self.reservation = Reservation.objects.create(
            customer=self.customer,
            room=self.room,
            check_in=date.today() + timedelta(days=1),
            check_out=date.today() + timedelta(days=4),
            guest_count=2,
        )

    def test_service_creates_invoice_with_item(self):
        invoice, created = create_invoice_for_reservation(self.reservation)
        self.assertTrue(created)
        self.assertEqual(self.reservation.invoice, invoice)
        self.assertEqual(invoice.items.count(), 1)
        item = invoice.items.first()
        self.assertEqual(item.quantity, self.reservation.nights)

    def test_generate_view_redirects_to_detail(self):
        response = self.client.get(reverse("core:invoice_generate", args=[self.reservation.pk]))
        invoice = self.reservation.invoice
        self.assertRedirects(response, reverse("core:invoice_detail", args=[invoice.pk]))

    def test_pdf_view_returns_pdf(self):
        invoice, _ = create_invoice_for_reservation(self.reservation)
        response = self.client.get(reverse("core:invoice_pdf", args=[invoice.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "application/pdf")
