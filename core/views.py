from __future__ import annotations

from collections import defaultdict
from datetime import date, timedelta

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from django.core.exceptions import PermissionDenied
from django.db.models import Q
from django.http import HttpResponse, HttpResponseRedirect
from django.shortcuts import get_object_or_404, render
from django.urls import reverse, reverse_lazy
from django.utils import timezone
from django.views import View
from django.views.generic import (
    CreateView,
    DeleteView,
    ListView,
    TemplateView,
    UpdateView,
)

from .forms import (
    CustomerForm,
    ReservationManageForm,
    ReservationRequestForm,
    RoomForm,
)
from .models import Customer, Invoice, Reservation, Room
from .services.invoices import (
    create_invoice_for_reservation,
    generate_invoice_pdf,
)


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

    def _resolve_month(self):
        today = timezone.localdate()
        month_str = self.request.GET.get("month")
        if month_str:
            try:
                year, month = map(int, month_str.split("-"))
                today = date(year, month, 1)
            except ValueError:
                pass
        month_start = today.replace(day=1)
        if month_start.month == 12:
            next_month = month_start.replace(year=month_start.year + 1, month=1)
        else:
            next_month = month_start.replace(month=month_start.month + 1)
        month_end = next_month - timedelta(days=1)
        return month_start, month_end, next_month

    def _build_week_headers(self, days):
        headers = []
        for day in days:
            week = day.isocalendar()[1]
            if headers and headers[-1]["week"] == week:
                headers[-1]["span"] += 1
            else:
                headers.append({"week": week, "span": 1})
        return headers

    def _build_room_segments(self, room, days, reservations_by_room):
        segments = []
        room_reservations = sorted(
            reservations_by_room.get(room.id, []), key=lambda r: r.check_in
        )
        total_days = len(days)
        idx = 0

        def find_active(day):
            for res in room_reservations:
                if res.check_in <= day < res.check_out:
                    return res
            return None

        while idx < total_days:
            day = days[idx]
            active = find_active(day)
            if active:
                span = 0
                while (
                    idx + span < total_days
                    and active.check_in <= days[idx + span] < active.check_out
                ):
                    span += 1
                end_date = days[idx + span - 1] + timedelta(days=1)
                try:
                    invoice_obj = active.invoice
                except Invoice.DoesNotExist:
                    invoice_obj = None
                segments.append(
                    {
                        "kind": "reservation",
                        "span": span,
                        "reservation": active,
                        "start_date": day,
                        "end_date": end_date,
                        "invoice": invoice_obj,
                    }
                )
                idx += span
            else:
                span = 1
                while idx + span < total_days:
                    next_day = days[idx + span]
                    if find_active(next_day):
                        break
                    span += 1
                end_date = days[idx + span - 1] + timedelta(days=1)
                free_days = [days[idx + offset] for offset in range(span)]
                segments.append(
                    {
                        "kind": "free",
                        "days": free_days,
                        "room": room,
                    }
                )
                idx += span
        return segments

    def _build_calendar(self, rooms, days, reservations):
        reservations_by_room = defaultdict(list)
        for res in reservations:
            reservations_by_room[res.room_id].append(res)

        calendar = []
        for room in rooms:
            segments = self._build_room_segments(room, days, reservations_by_room)
            calendar.append({"room": room, "segments": segments})
        return calendar

    def _daily_availability(self, days, reservations, total_rooms):
        availability = {}
        for day in days:
            occupied = sum(
                1 for res in reservations if res.check_in <= day < res.check_out
            )
            availability[day] = max(total_rooms - occupied, 0)
        return availability

    def get_context_data(self, **kwargs):
        reservation_form = kwargs.get("reservation_form")
        context = super().get_context_data(**kwargs)
        month_start, month_end, next_month = self._resolve_month()
        total_days = (month_end - month_start).days + 1
        days = [month_start + timedelta(days=i) for i in range(total_days)]

        rooms = Room.objects.order_by("number")
        reservations = (
            Reservation.objects.filter(
                check_out__gt=month_start, check_in__lt=next_month
            )
            .select_related("customer", "room", "invoice")
        )
        total_rooms = rooms.count()

        week_headers = self._build_week_headers(days)
        availability = self._daily_availability(days, reservations, total_rooms)
        day_cards = [{"date": day, "free": availability[day]} for day in days]

        context.update(
            {
                "month_start": month_start,
                "month_end": month_end,
                "calendar_days": day_cards,
                "week_headers": week_headers,
                "room_calendar": self._build_calendar(rooms, days, reservations),
                "reservation_form": reservation_form
                or ReservationRequestForm(
                    initial={
                        "check_in": self.request.GET.get("check_in"),
                        "check_out": self.request.GET.get("check_out"),
                        "room": self.request.GET.get("room"),
                    }
                ),
                "prev_month": (month_start - timedelta(days=1)).replace(day=1),
                "next_month": next_month,
                "current_month_label": month_start.strftime("%B %Y"),
                "customers": Customer.objects.order_by("full_name"),
            }
        )
        return context


class ReservationCreateView(StaffPermissionRequiredMixin, View):
    permission_required = "core.can_manage_reservations"

    def post(self, request, *args, **kwargs):
        form = ReservationRequestForm(request.POST)
        if form.is_valid():
            reservation = form.save(user=request.user)
            messages.success(
                request,
                f"Reservierung für {reservation.customer} ({reservation.room}) gespeichert.",
            )
            return HttpResponseRedirect(reverse("core:dashboard"))

        messages.error(request, "Reservierung konnte nicht angelegt werden.")
        dashboard = DashboardView()
        dashboard.request = request
        context = dashboard.get_context_data(reservation_form=form)
        return render(request, dashboard.template_name, context, status=400)


class SearchableListMixin:
    search_fields: tuple[str, ...] = ()

    def get_search_query(self):
        return self.request.GET.get("q", "").strip()

    def get_queryset(self):
        queryset = super().get_queryset()
        query = self.get_search_query()
        if query and self.search_fields:
            conditions = Q()
            for field in self.search_fields:
                conditions |= Q(**{f"{field}__icontains": query})
            queryset = queryset.filter(conditions)
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["search_query"] = self.get_search_query()
        return context


class RoomListView(
    StaffPermissionRequiredMixin, SearchableListMixin, ListView
):
    permission_required = "core.can_manage_rooms"
    template_name = "core/rooms/list.html"
    context_object_name = "rooms"
    model = Room
    search_fields = ("number", "category", "description")


class RoomCreateView(StaffPermissionRequiredMixin, CreateView):
    permission_required = "core.can_manage_rooms"
    template_name = "core/rooms/form.html"
    form_class = RoomForm
    success_url = reverse_lazy("core:rooms_list")


class RoomUpdateView(StaffPermissionRequiredMixin, UpdateView):
    permission_required = "core.can_manage_rooms"
    template_name = "core/rooms/form.html"
    form_class = RoomForm
    model = Room
    success_url = reverse_lazy("core:rooms_list")


class RoomDeleteView(StaffPermissionRequiredMixin, DeleteView):
    permission_required = "core.can_manage_rooms"
    template_name = "core/rooms/confirm_delete.html"
    model = Room
    success_url = reverse_lazy("core:rooms_list")


class CustomerListView(
    StaffPermissionRequiredMixin, SearchableListMixin, ListView
):
    permission_required = "core.can_manage_customers"
    template_name = "core/customers/list.html"
    context_object_name = "customers"
    model = Customer
    search_fields = ("full_name", "company", "email", "phone_number")


class CustomerCreateView(StaffPermissionRequiredMixin, CreateView):
    permission_required = "core.can_manage_customers"
    template_name = "core/customers/form.html"
    form_class = CustomerForm
    success_url = reverse_lazy("core:customers_list")


class CustomerUpdateView(StaffPermissionRequiredMixin, UpdateView):
    permission_required = "core.can_manage_customers"
    template_name = "core/customers/form.html"
    form_class = CustomerForm
    model = Customer
    success_url = reverse_lazy("core:customers_list")


class CustomerDeleteView(StaffPermissionRequiredMixin, DeleteView):
    permission_required = "core.can_manage_customers"
    template_name = "core/customers/confirm_delete.html"
    model = Customer
    success_url = reverse_lazy("core:customers_list")


class ReservationListView(
    StaffPermissionRequiredMixin, SearchableListMixin, ListView
):
    permission_required = "core.can_manage_reservations"
    template_name = "core/reservations/list.html"
    context_object_name = "reservations"
    model = Reservation
    search_fields = (
        "customer__full_name",
        "room__number",
        "notes",
    )
    paginate_by = 25

    def get_queryset(self):
        queryset = super().get_queryset()
        status = self.request.GET.get("status")
        if status:
            queryset = queryset.filter(status=status)
        return queryset.select_related("customer", "room", "invoice")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["status_filter"] = self.request.GET.get("status", "")
        context["status_choices"] = Reservation.Status.choices
        return context


class ReservationCreateViewCRUD(StaffPermissionRequiredMixin, CreateView):
    permission_required = "core.can_manage_reservations"
    template_name = "core/reservations/form.html"
    form_class = ReservationManageForm
    success_url = reverse_lazy("core:reservations_list")

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["user"] = self.request.user
        return kwargs


class ReservationUpdateView(ReservationCreateViewCRUD, UpdateView):
    model = Reservation

    def get_initial(self):
        initial = super().get_initial()
        requested_status = self.request.GET.get("set_status")
        valid_statuses = {choice[0] for choice in Reservation.Status.choices}
        if requested_status in valid_statuses:
            initial["status"] = requested_status
        return initial


class ReservationDeleteView(StaffPermissionRequiredMixin, DeleteView):
    permission_required = "core.can_manage_reservations"
    template_name = "core/reservations/confirm_delete.html"
    model = Reservation
    success_url = reverse_lazy("core:reservations_list")


class InvoiceListView(
    StaffPermissionRequiredMixin, SearchableListMixin, ListView
):
    permission_required = "core.can_manage_invoices"
    template_name = "core/invoices/list.html"
    context_object_name = "invoices"
    model = Invoice
    search_fields = (
        "number",
        "reservation__customer__full_name",
        "reservation__room__number",
    )

    def get_queryset(self):
        queryset = (
            super()
            .get_queryset()
            .select_related("reservation__customer", "reservation__room")
        )
        status = self.request.GET.get("status")
        if status:
            queryset = queryset.filter(status=status)
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["status_choices"] = Invoice.Status.choices
        context["status_filter"] = self.request.GET.get("status", "")
        return context


class InvoiceDetailView(StaffPermissionRequiredMixin, TemplateView):
    permission_required = "core.can_manage_invoices"
    template_name = "core/invoices/detail.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        invoice = get_object_or_404(
            Invoice.objects.select_related(
                "reservation__customer", "reservation__room"
            ).prefetch_related("items"),
            pk=self.kwargs["pk"],
        )
        context["invoice"] = invoice
        return context


class InvoiceGenerateView(StaffPermissionRequiredMixin, View):
    permission_required = "core.can_manage_invoices"

    def get(self, request, *args, **kwargs):
        reservation = get_object_or_404(
            Reservation.objects.select_related("room", "customer"),
            pk=kwargs["pk"],
        )
        invoice, created = create_invoice_for_reservation(reservation)
        if created:
            messages.success(
                request, f"Rechnung {invoice.number} wurde erzeugt."
            )
        else:
            messages.info(
                request, f"Rechnung {invoice.number} existiert bereits."
            )
        return HttpResponseRedirect(reverse("core:invoice_detail", args=[invoice.pk]))


class InvoicePDFView(StaffPermissionRequiredMixin, View):
    permission_required = "core.can_manage_invoices"

    def get(self, request, *args, **kwargs):
        invoice = get_object_or_404(
            Invoice.objects.select_related(
                "reservation__customer", "reservation__room"
            ).prefetch_related("items"),
            pk=kwargs["pk"],
        )
        pdf_path = generate_invoice_pdf(
            invoice, base_url=request.build_absolute_uri("/")
        )
        with open(pdf_path, "rb") as pdf_file:
            response = HttpResponse(pdf_file.read(), content_type="application/pdf")
            response[
                "Content-Disposition"
            ] = f'inline; filename="invoice-{invoice.number}.pdf"'
            return response
