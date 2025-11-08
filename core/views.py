from __future__ import annotations

from collections import defaultdict
from datetime import date, timedelta

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from django.core.exceptions import PermissionDenied
from django.http import HttpResponseRedirect
from django.shortcuts import render
from django.urls import reverse
from django.utils import timezone
from django.views import View
from django.views.generic import TemplateView

from .forms import ReservationRequestForm
from .models import Customer, Reservation, Room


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
                segments.append(
                    {
                        "kind": "reservation",
                        "span": span,
                        "reservation": active,
                        "start_date": day,
                        "end_date": end_date,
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
        reservations = Reservation.objects.filter(
            check_out__gt=month_start, check_in__lt=next_month
        ).select_related("customer", "room")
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
