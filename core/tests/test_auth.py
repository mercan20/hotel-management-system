from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.core.exceptions import PermissionDenied
from django.test import RequestFactory, TestCase
from django.urls import reverse
from django.views.generic import TemplateView

from core.views import DashboardView, StaffPermissionRequiredMixin


class LoginFlowTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="emp001",
            password="pass12345",
            is_staff=True,
        )

    def test_login_page_renders(self):
        response = self.client.get(reverse("core:login"))
        self.assertContains(response, "Mitarbeiter-Login")

    def test_dashboard_requires_authentication(self):
        dashboard_url = reverse("core:dashboard")
        response = self.client.get(dashboard_url)
        login_url = reverse("core:login")
        self.assertRedirects(response, f"{login_url}?next={dashboard_url}")

    def test_successful_login_redirects_to_dashboard(self):
        response = self.client.post(
            reverse("core:login"),
            {"username": "emp001", "password": "pass12345"},
        )
        self.assertRedirects(response, reverse("core:dashboard"))

    def test_logout_redirects_to_login(self):
        self.client.force_login(self.user)
        response = self.client.post(reverse("core:logout"))
        self.assertRedirects(response, reverse("core:login"))

    def test_dashboard_denies_non_staff_users(self):
        regular_user = get_user_model().objects.create_user(
            username="guest01",
            password="pass12345",
            is_staff=False,
        )
        self.client.force_login(regular_user)
        response = self.client.get(reverse("core:dashboard"))
        self.assertEqual(response.status_code, 403)


class StaffPermissionRequiredMixinTests(TestCase):
    class DummyProtectedView(StaffPermissionRequiredMixin, TemplateView):
        permission_required = "core.can_manage_rooms"
        template_name = "core/dashboard.html"

    def setUp(self):
        self.factory = RequestFactory()
        self.user = get_user_model().objects.create_user(
            username="emp002",
            password="pass12345",
            is_staff=True,
        )

    def test_missing_permission_raises(self):
        request = self.factory.get("/dummy")
        request.user = self.user
        with self.assertRaises(PermissionDenied):
            self.DummyProtectedView.as_view()(request)

    def test_permission_allows_access(self):
        permission = Permission.objects.get(codename="can_manage_rooms")
        self.user.user_permissions.add(permission)
        request = self.factory.get("/dummy")
        request.user = self.user
        response = self.DummyProtectedView.as_view()(request)
        self.assertEqual(response.status_code, 200)

    def test_non_staff_user_blocked(self):
        self.user.is_staff = False
        self.user.save()
        permission = Permission.objects.get(codename="can_manage_rooms")
        self.user.user_permissions.add(permission)
        request = self.factory.get("/dummy")
        request.user = self.user
        with self.assertRaises(PermissionDenied):
            self.DummyProtectedView.as_view()(request)
