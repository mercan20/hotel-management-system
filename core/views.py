from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from django.core.exceptions import PermissionDenied
from django.views.generic import TemplateView


class StaffOnlyMixin(LoginRequiredMixin):
    """Restricts access to authenticated staff accounts."""

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return self.handle_no_permission()
        if not request.user.is_staff:
            raise PermissionDenied("Nur Mitarbeiter haben Zugriff auf dieses Modul.")
        return super().dispatch(request, *args, **kwargs)


class StaffPermissionRequiredMixin(StaffOnlyMixin, PermissionRequiredMixin):
    """Base mixin enforcing staff login plus specific permission."""

    raise_exception = True
    permission_required = None


class DashboardView(StaffOnlyMixin, TemplateView):
    template_name = "core/dashboard.html"
