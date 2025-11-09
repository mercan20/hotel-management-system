from datetime import timedelta
from decimal import Decimal

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _


class Room(models.Model):
    class Category(models.TextChoices):
        SINGLE = "single", _("Einzelzimmer")
        DOUBLE = "double", _("Doppelzimmer")
        APARTMENT = "apartment", _("Apartment")
        SUITE = "suite", _("Suite")

    class Status(models.TextChoices):
        ACTIVE = "active", _("Aktiv")
        INACTIVE = "inactive", _("Inaktiv")
        MAINTENANCE = "maintenance", _("Wartung")

    number = models.CharField(max_length=10, unique=True)
    category = models.CharField(max_length=20, choices=Category.choices)
    floor = models.CharField(max_length=10, blank=True)
    price_per_night = models.DecimalField(max_digits=8, decimal_places=2)
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.ACTIVE
    )
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["number"]
        permissions = (
            ("can_manage_rooms", _("Kann Zimmer verwalten")),
        )

    def __str__(self) -> str:
        return f"Zimmer {self.number}"


class Customer(models.Model):
    full_name = models.CharField(max_length=255)
    company = models.CharField(max_length=255, blank=True)
    email = models.EmailField(blank=True)
    phone_number = models.CharField(max_length=50)
    address = models.TextField(blank=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["full_name"]
        permissions = (
            ("can_manage_customers", _("Kann Kunden verwalten")),
        )

    def __str__(self) -> str:
        return self.full_name


class ReservationQuerySet(models.QuerySet):
    def overlapping(self, room, check_in, check_out):
        return self.filter(room=room).filter(
            check_in__lt=check_out, check_out__gt=check_in
        )


class Reservation(models.Model):
    class Status(models.TextChoices):
        DRAFT = "draft", _("Entwurf")
        CONFIRMED = "confirmed", _("Bestätigt")
        CHECKED_IN = "checked_in", _("Eingecheckt")
        CHECKED_OUT = "checked_out", _("Ausgecheckt")
        CANCELLED = "cancelled", _("Storniert")

        @classmethod
        def blocking_statuses(cls):
            return (
                cls.DRAFT,
                cls.CONFIRMED,
                cls.CHECKED_IN,
            )

    customer = models.ForeignKey(Customer, on_delete=models.PROTECT)
    room = models.ForeignKey(Room, on_delete=models.PROTECT)
    check_in = models.DateField()
    check_out = models.DateField()
    guest_count = models.PositiveSmallIntegerField(default=1)
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.CONFIRMED
    )
    notes = models.TextField(blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="created_reservations",
    )
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="updated_reservations",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = ReservationQuerySet.as_manager()

    class Meta:
        ordering = ["-check_in", "room__number"]
        indexes = [
            models.Index(fields=["room", "check_in", "check_out"]),
        ]
        permissions = (
            ("can_manage_reservations", _("Kann Reservierungen verwalten")),
        )

    def __str__(self) -> str:
        return f"{self.customer} – {self.room} ({self.check_in} → {self.check_out})"

    @property
    def nights(self) -> int:
        return (self.check_out - self.check_in).days

    def clean(self):
        super().clean()
        if not self.check_in or not self.check_out or not self.room_id:
            return
        if self.check_in >= self.check_out:
            raise ValidationError(_("Abreise muss nach der Anreise liegen."))
        if self.room.status != Room.Status.ACTIVE:
            raise ValidationError(_("Das Zimmer ist aktuell nicht buchbar."))

        overlaps = (
            Reservation.objects.exclude(pk=self.pk)
            .filter(status__in=Reservation.Status.blocking_statuses())
            .overlapping(self.room, self.check_in, self.check_out)
        )
        if overlaps.exists():
            raise ValidationError(
                _("Das Zimmer ist im gewählten Zeitraum bereits reserviert.")
            )

    def invoice_or_none(self):
        try:
            return self.invoice
        except Invoice.DoesNotExist:
            return None


def default_due_date():
    return timezone.now().date() + timedelta(days=7)


class Invoice(models.Model):
    class Status(models.TextChoices):
        DRAFT = "draft", _("Entwurf")
        SENT = "sent", _("Gesendet")
        PAID = "paid", _("Bezahlt")

    reservation = models.OneToOneField(
        Reservation, on_delete=models.CASCADE, related_name="invoice"
    )
    number = models.CharField(max_length=32, unique=True, editable=False)
    issue_date = models.DateField(default=timezone.now)
    due_date = models.DateField(default=default_due_date)
    currency = models.CharField(max_length=3, default="EUR")
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.DRAFT
    )
    net_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    tax_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    gross_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    pdf_file = models.FileField(upload_to="invoices/", blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-issue_date", "number"]
        permissions = (
            ("can_manage_invoices", _("Kann Rechnungen verwalten")),
        )

    def __str__(self) -> str:
        return f"Rechnung {self.number}"

    def generate_number(self) -> str:
        prefix = timezone.now().strftime("%Y%m")
        latest = (
            Invoice.objects.filter(number__startswith=prefix)
            .order_by("-number")
            .values_list("number", flat=True)
            .first()
        )
        running = int(latest.split("-")[-1]) + 1 if latest else 1
        return f"{prefix}-{running:04d}"

    def recalculate_totals(self, commit: bool = True):
        totals = self.items.aggregate(
            net=models.Sum("net_amount"), tax=models.Sum("tax_amount")
        )
        self.net_amount = totals.get("net") or 0
        self.tax_amount = totals.get("tax") or 0
        self.gross_amount = self.net_amount + self.tax_amount
        if commit:
            super().save(
                update_fields=[
                    "net_amount",
                    "tax_amount",
                    "gross_amount",
                    "updated_at",
                ]
            )

    def save(self, *args, **kwargs):
        if not self.number:
            self.number = self.generate_number()
        super().save(*args, **kwargs)


class InvoiceItem(models.Model):
    invoice = models.ForeignKey(
        Invoice, on_delete=models.CASCADE, related_name="items"
    )
    description = models.CharField(max_length=255)
    quantity = models.PositiveIntegerField(default=1)
    unit_price = models.DecimalField(max_digits=8, decimal_places=2)
    tax_rate = models.DecimalField(
        max_digits=4,
        decimal_places=2,
        default=Decimal("0.19"),
        help_text=_("Steuersatz als Dezimalzahl, z. B. 0.19"),
    )
    net_amount = models.DecimalField(max_digits=9, decimal_places=2, editable=False)
    tax_amount = models.DecimalField(max_digits=9, decimal_places=2, editable=False)

    class Meta:
        ordering = ["invoice", "id"]

    def __str__(self) -> str:
        return self.description

    def save(self, *args, **kwargs):
        self.net_amount = self.quantity * self.unit_price
        self.tax_amount = self.net_amount * self.tax_rate
        super().save(*args, **kwargs)
        self.invoice.recalculate_totals()

    def delete(self, *args, **kwargs):
        invoice = self.invoice
        super().delete(*args, **kwargs)
        invoice.recalculate_totals()
