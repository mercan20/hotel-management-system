from __future__ import annotations

from typing import Optional

from django import forms
from django.utils import timezone

from .models import Customer, Reservation, Room


class ReservationRequestForm(forms.Form):
    room = forms.ModelChoiceField(queryset=Room.objects.none())
    check_in = forms.DateField(widget=forms.DateInput(attrs={"type": "date"}))
    check_out = forms.DateField(widget=forms.DateInput(attrs={"type": "date"}))
    guest_count = forms.IntegerField(min_value=1, max_value=10, initial=1)
    notes = forms.CharField(widget=forms.Textarea, required=False)

    customer = forms.ModelChoiceField(
        queryset=Customer.objects.none(),
        required=False,
        label="Vorhandener Kunde",
    )
    new_customer_name = forms.CharField(required=False, label="Neuer Kunde – Name")
    new_customer_email = forms.EmailField(required=False, label="Neuer Kunde – Email")
    new_customer_phone = forms.CharField(
        required=False, label="Neuer Kunde – Telefonnummer"
    )
    new_customer_company = forms.CharField(required=False, label="Firma")
    new_customer_address = forms.CharField(
        required=False,
        widget=forms.Textarea,
        label="Adresse",
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["room"].queryset = Room.objects.filter(
            status=Room.Status.ACTIVE
        ).order_by("number")
        self.fields["customer"].queryset = Customer.objects.order_by("full_name")

    def clean(self):
        data = super().clean()
        check_in = data.get("check_in")
        check_out = data.get("check_out")
        room: Optional[Room] = data.get("room")

        if check_in and check_out and check_in >= check_out:
            raise forms.ValidationError("Abreise muss nach der Anreise liegen.")

        if check_in and check_in < timezone.localdate():
            raise forms.ValidationError("Vergangene Tage können nicht gebucht werden.")

        has_existing = data.get("customer")
        new_customer_name = data.get("new_customer_name")
        if not has_existing and not new_customer_name:
            raise forms.ValidationError(
                "Bitte bestehenden Kunden wählen oder neue Kundendaten eingeben."
            )
        if not has_existing:
            if not data.get("new_customer_email"):
                raise forms.ValidationError("E-Mail für neuen Kunden erforderlich.")
            if not data.get("new_customer_phone"):
                raise forms.ValidationError("Telefonnummer für neuen Kunden erforderlich.")

        if room and check_in and check_out:
            overlaps = (
                Reservation.objects.filter(room=room)
                .filter(status__in=Reservation.Status.blocking_statuses())
                .filter(check_in__lt=check_out, check_out__gt=check_in)
                .count()
            )
            if overlaps:
                raise forms.ValidationError(
                    "Das Zimmer ist im gewünschten Zeitraum bereits belegt."
                )
        return data

    def _build_customer(self) -> Customer:
        existing = self.cleaned_data.get("customer")
        if existing:
            return existing

        return Customer.objects.create(
            full_name=self.cleaned_data["new_customer_name"],
            email=self.cleaned_data.get("new_customer_email"),
            phone_number=self.cleaned_data.get("new_customer_phone"),
            company=self.cleaned_data.get("new_customer_company") or "",
            address=self.cleaned_data.get("new_customer_address") or "",
        )

    def save(self, user=None) -> Reservation:
        customer = self._build_customer()
        reservation = Reservation.objects.create(
            customer=customer,
            room=self.cleaned_data["room"],
            check_in=self.cleaned_data["check_in"],
            check_out=self.cleaned_data["check_out"],
            guest_count=self.cleaned_data["guest_count"],
            notes=self.cleaned_data.get("notes") or "",
            created_by=user,
            updated_by=user,
        )
        return reservation
