from __future__ import annotations

from typing import Optional

from django import forms
from django.utils import timezone

from .models import Customer, Reservation, Room


class ReservationRequestForm(forms.Form):
    STATUS_CHOICES = [
        (Reservation.Status.CONFIRMED, "Sichere Reservierung / Buchung"),
        (Reservation.Status.DRAFT, "Anfrage (noch offen)"),
    ]

    room = forms.ModelChoiceField(
        queryset=Room.objects.none(),
        widget=forms.Select(attrs={"class": "form-select form-select-sm"}),
    )
    check_in = forms.DateField(
        widget=forms.DateInput(
            attrs={"type": "date", "class": "form-control form-control-sm"}
        )
    )
    check_out = forms.DateField(
        widget=forms.DateInput(
            attrs={"type": "date", "class": "form-control form-control-sm"}
        )
    )
    status = forms.ChoiceField(
        choices=STATUS_CHOICES,
        initial=Reservation.Status.CONFIRMED,
        widget=forms.Select(attrs={"class": "form-select form-select-sm"}),
    )
    guest_count = forms.IntegerField(
        min_value=1,
        max_value=10,
        initial=1,
        widget=forms.NumberInput(attrs={"class": "form-control form-control-sm"}),
    )
    notes = forms.CharField(
        label="Notizen",
        widget=forms.Textarea(
            attrs={"class": "form-control form-control-sm", "rows": 4}
        ),
        required=False,
    )

    customer_id = forms.IntegerField(required=False, widget=forms.HiddenInput())
    customer_name = forms.CharField(
        label="Name", widget=forms.TextInput(attrs={"class": "form-control form-control-sm"})
    )
    customer_email = forms.EmailField(
        label="E-Mail",
        widget=forms.EmailInput(attrs={"class": "form-control form-control-sm"}),
        required=False,
    )
    customer_phone = forms.CharField(
        label="Telefon",
        widget=forms.TextInput(attrs={"class": "form-control form-control-sm"}),
    )
    customer_company = forms.CharField(
        required=False,
        label="Firma",
        widget=forms.TextInput(attrs={"class": "form-control form-control-sm"}),
    )
    customer_address = forms.CharField(
        required=False,
        widget=forms.Textarea(
            attrs={"class": "form-control form-control-sm", "rows": 3}
        ),
        label="Adresse",
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["room"].queryset = Room.objects.filter(
            status=Room.Status.ACTIVE
        ).order_by("number")

    def clean(self):
        data = super().clean()
        check_in = data.get("check_in")
        check_out = data.get("check_out")
        room: Optional[Room] = data.get("room")

        if check_in and check_out and check_in >= check_out:
            raise forms.ValidationError("Abreise muss nach der Anreise liegen.")

        if check_in and check_in < timezone.localdate():
            raise forms.ValidationError("Vergangene Tage können nicht gebucht werden.")

        customer_name = data.get("customer_name")
        customer_phone = data.get("customer_phone")
        if not customer_name or not customer_phone:
            raise forms.ValidationError(
                "Name und Telefonnummer sind Pflichtfelder für Kunden."
            )
        customer_id = data.get("customer_id")
        if customer_id:
            if not Customer.objects.filter(pk=customer_id).exists():
                raise forms.ValidationError("Ausgewählter Kunde existiert nicht mehr.")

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
        customer_id = self.cleaned_data.get("customer_id")
        data = {
            "full_name": self.cleaned_data["customer_name"],
            "email": self.cleaned_data["customer_email"],
            "phone_number": self.cleaned_data["customer_phone"],
            "company": self.cleaned_data.get("customer_company") or "",
            "address": self.cleaned_data.get("customer_address") or "",
        }
        if customer_id:
            try:
                customer = Customer.objects.get(pk=customer_id)
            except Customer.DoesNotExist as exc:
                raise forms.ValidationError("Ausgewählter Kunde existiert nicht mehr.") from exc
            customer.full_name = data["full_name"]
            customer.email = data["email"]
            customer.phone_number = data["phone_number"]
            customer.company = data["company"]
            customer.address = data["address"]
            customer.save()
            return customer
        return Customer.objects.create(**data)

    def save(self, user=None) -> Reservation:
        customer = self._build_customer()
        reservation = Reservation.objects.create(
            customer=customer,
            room=self.cleaned_data["room"],
            check_in=self.cleaned_data["check_in"],
            check_out=self.cleaned_data["check_out"],
            status=self.cleaned_data["status"],
            guest_count=self.cleaned_data["guest_count"],
            notes=self.cleaned_data.get("notes") or "",
            created_by=user,
            updated_by=user,
        )
        return reservation


class RoomForm(forms.ModelForm):
    class Meta:
        model = Room
        fields = [
            "number",
            "category",
            "floor",
            "price_per_night",
            "status",
            "description",
        ]
        widgets = {
            "description": forms.Textarea(attrs={"rows": 2, "class": "form-control"}),
            "floor": forms.TextInput(attrs={"class": "form-control"}),
            "price_per_night": forms.NumberInput(attrs={"class": "form-control"}),
            "number": forms.TextInput(attrs={"class": "form-control"}),
            "status": forms.Select(attrs={"class": "form-select"}),
            "category": forms.Select(attrs={"class": "form-select"}),
        }


class CustomerForm(forms.ModelForm):
    class Meta:
        model = Customer
        fields = [
            "full_name",
            "company",
            "email",
            "phone_number",
            "address",
            "notes",
        ]
        widgets = {
            "address": forms.Textarea(attrs={"rows": 2, "class": "form-control"}),
            "notes": forms.Textarea(attrs={"rows": 2, "class": "form-control"}),
            "full_name": forms.TextInput(attrs={"class": "form-control"}),
            "company": forms.TextInput(attrs={"class": "form-control"}),
            "email": forms.EmailInput(attrs={"class": "form-control"}),
            "phone_number": forms.TextInput(attrs={"class": "form-control"}),
        }


class ReservationManageForm(forms.ModelForm):
    class Meta:
        model = Reservation
        fields = [
            "customer",
            "room",
            "check_in",
            "check_out",
            "guest_count",
            "status",
            "notes",
        ]
        widgets = {
            "check_in": forms.DateInput(
                format="%Y-%m-%d",
                attrs={"type": "date", "class": "form-control"},
            ),
            "check_out": forms.DateInput(
                format="%Y-%m-%d",
                attrs={"type": "date", "class": "form-control"},
            ),
            "notes": forms.Textarea(attrs={"rows": 3, "class": "form-control"}),
            "guest_count": forms.NumberInput(attrs={"class": "form-control"}),
            "status": forms.Select(attrs={"class": "form-select"}),
            "customer": forms.Select(attrs={"class": "form-select"}),
            "room": forms.Select(attrs={"class": "form-select"}),
        }

    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop("user", None)
        super().__init__(*args, **kwargs)
        self.fields["customer"].queryset = Customer.objects.order_by("full_name")
        self.fields["room"].queryset = Room.objects.filter(
            status=Room.Status.ACTIVE
        ).order_by("number")
        iso_formats = ["%Y-%m-%d"]
        self.fields["check_in"].input_formats = iso_formats
        self.fields["check_out"].input_formats = iso_formats

    def save(self, commit=True):
        instance: Reservation = super().save(commit=False)
        if self.user and not instance.pk:
            instance.created_by = self.user
        if self.user:
            instance.updated_by = self.user
        if commit:
            instance.save()
        return instance
