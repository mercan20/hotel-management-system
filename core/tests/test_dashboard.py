from datetime import date, timedelta

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.test import TestCase
from django.urls import reverse

from core.forms import ReservationRequestForm
from core.models import Customer, Reservation, Room


class DashboardViewTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="dash-user",
            password="abc12345",
            is_staff=True,
        )
        self.room = Room.objects.create(
            number="101",
            category=Room.Category.SINGLE,
            price_per_night=100,
            status=Room.Status.ACTIVE,
        )
        self.customer = Customer.objects.create(
            full_name="Max Mustermann",
            email="max@example.com",
            phone_number="+4912345",
        )
        self.reservation = Reservation.objects.create(
            customer=self.customer,
            room=self.room,
            check_in=date.today() + timedelta(days=1),
            check_out=date.today() + timedelta(days=3),
            guest_count=1,
        )

    def test_dashboard_renders_calendar(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse("core:dashboard"))
        self.assertContains(response, "Zimmerbelegung")
        self.assertContains(response, "Max Mustermann")
        self.assertIn("room_calendar", response.context)
        self.assertGreater(len(response.context["calendar_days"]), 0)
        self.assertIn("week_headers", response.context)
        segments = response.context["room_calendar"][0]["segments"]
        self.assertTrue(any(segment["kind"] == "reservation" for segment in segments))

    def test_reservation_segment_span_matches_nights(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse("core:dashboard"))
        segments = response.context["room_calendar"][0]["segments"]
        reservation_segment = next(seg for seg in segments if seg["kind"] == "reservation")
        expected_span = (self.reservation.check_out - self.reservation.check_in).days
        self.assertEqual(reservation_segment["span"], expected_span)

    def test_daily_availability_information_present(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse("core:dashboard"))
        day_cards = response.context["calendar_days"]
        for card in day_cards:
            day = card["date"]
            expected_free = 1
            if self.reservation.check_in <= day < self.reservation.check_out:
                expected_free -= 1
            self.assertEqual(card["free"], expected_free)


class ReservationRequestFormTests(TestCase):
    def setUp(self):
        self.room = Room.objects.create(
            number="201",
            category=Room.Category.DOUBLE,
            price_per_night=150,
            status=Room.Status.ACTIVE,
        )
        self.customer = Customer.objects.create(
            full_name="Anna Kunde",
            email="anna@example.com",
            phone_number="+49111",
        )

    def test_existing_customer_reservation(self):
        form = ReservationRequestForm(
            data={
                "room": self.room.id,
                "check_in": date.today() + timedelta(days=5),
                "check_out": date.today() + timedelta(days=7),
                "status": Reservation.Status.CONFIRMED,
                "guest_count": 2,
                "customer_id": self.customer.id,
                "customer_name": self.customer.full_name,
                "customer_email": self.customer.email,
                "customer_phone": self.customer.phone_number,
            }
        )
        self.assertTrue(form.is_valid(), form.errors)
        reservation = form.save()
        self.assertEqual(reservation.customer, self.customer)

    def test_creates_new_customer(self):
        form = ReservationRequestForm(
            data={
                "room": self.room.id,
                "check_in": date.today() + timedelta(days=8),
                "check_out": date.today() + timedelta(days=10),
                "status": Reservation.Status.DRAFT,
                "guest_count": 1,
                "customer_name": "Neu Gast",
                "customer_email": "neu@example.com",
                "customer_phone": "+49999",
            }
        )
        self.assertTrue(form.is_valid(), form.errors)
        reservation = form.save()
        self.assertEqual(reservation.customer.full_name, "Neu Gast")
        self.assertEqual(reservation.status, Reservation.Status.DRAFT)


class ReservationCreateViewTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="creator",
            password="abc12345",
            is_staff=True,
        )
        perm = Permission.objects.get(codename="can_manage_reservations")
        self.user.user_permissions.add(perm)
        self.room = Room.objects.create(
            number="301",
            category=Room.Category.SUITE,
            price_per_night=250,
            status=Room.Status.ACTIVE,
        )

    def test_create_view_creates_reservation(self):
        self.client.force_login(self.user)
        response = self.client.post(
            reverse("core:reservation_create"),
            data={
                "room": self.room.id,
                "check_in": date.today() + timedelta(days=2),
                "check_out": date.today() + timedelta(days=4),
                "status": Reservation.Status.CONFIRMED,
                "guest_count": 2,
                "customer_name": "Business Gast",
                "customer_email": "biz@example.com",
                "customer_phone": "+49222",
            },
        )
        self.assertRedirects(response, reverse("core:dashboard"))
        self.assertEqual(Reservation.objects.count(), 1)

    def test_missing_permission_denied(self):
        other_user = get_user_model().objects.create_user(
            username="no-perm",
            password="abc12345",
            is_staff=True,
        )
        self.client.force_login(other_user)
        response = self.client.post(
            reverse("core:reservation_create"),
            data={
                "room": self.room.id,
                "check_in": date.today() + timedelta(days=2),
                "check_out": date.today() + timedelta(days=4),
                "status": Reservation.Status.CONFIRMED,
                "guest_count": 2,
                "customer_name": "Blocked",
                "customer_email": "blocked@example.com",
                "customer_phone": "+49333",
            },
        )
        self.assertEqual(response.status_code, 403)
