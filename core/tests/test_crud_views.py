from datetime import date, timedelta

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.test import TestCase
from django.urls import reverse

from core.models import Customer, Reservation, Room


class CrudViewsTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="crud-user",
            password="pass12345",
            is_staff=True,
        )
        # assign all perms
        perms = Permission.objects.filter(
            codename__in=[
                "can_manage_rooms",
                "can_manage_customers",
                "can_manage_reservations",
            ]
        )
        self.user.user_permissions.add(*perms)
        self.client.force_login(self.user)
        self.room = Room.objects.create(
            number="11",
            category=Room.Category.SINGLE,
            price_per_night=80,
            status=Room.Status.ACTIVE,
        )
        self.customer = Customer.objects.create(
            full_name="CRUD Tester",
            phone_number="+490",
        )
        self.reservation = Reservation.objects.create(
            customer=self.customer,
            room=self.room,
            check_in=date.today() + timedelta(days=1),
            check_out=date.today() + timedelta(days=3),
            guest_count=1,
        )

    def test_room_list_access(self):
        response = self.client.get(reverse("core:rooms_list"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.room.number)

    def test_create_room(self):
        response = self.client.post(
            reverse("core:rooms_create"),
            {
                "number": "12",
                "category": Room.Category.DOUBLE,
                "floor": "1",
                "price_per_night": 120,
                "status": Room.Status.ACTIVE,
                "description": "",
            },
        )
        self.assertRedirects(response, reverse("core:rooms_list"))
        self.assertTrue(Room.objects.filter(number="12").exists())

    def test_customer_list_search(self):
        response = self.client.get(reverse("core:customers_list"), {"q": "CRUD"})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "CRUD Tester")

    def test_reservation_update_view(self):
        response = self.client.post(
            reverse("core:reservations_edit", args=[self.reservation.pk]),
            {
                "customer": self.customer.pk,
                "room": self.room.pk,
                "check_in": self.reservation.check_in,
                "check_out": self.reservation.check_out,
                "guest_count": 2,
                "status": Reservation.Status.CONFIRMED,
                "notes": "Update Test",
            },
        )
        self.assertRedirects(response, reverse("core:reservations_list"))
        self.reservation.refresh_from_db()
        self.assertEqual(self.reservation.guest_count, 2)

    def test_reservation_edit_prefills_checked_in(self):
        url = f"{reverse('core:reservations_edit', args=[self.reservation.pk])}?set_status=checked_in"
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        form = response.context["form"]
        self.assertEqual(form.initial.get("status"), Reservation.Status.CHECKED_IN)
