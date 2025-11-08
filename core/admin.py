from django.contrib import admin

from .models import Customer, Invoice, InvoiceItem, Reservation, Room


@admin.register(Room)
class RoomAdmin(admin.ModelAdmin):
    list_display = ("number", "category", "status", "price_per_night")
    list_filter = ("category", "status")
    search_fields = ("number",)
    list_editable = ("status",)


@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = ("full_name", "company", "email", "phone_number")
    search_fields = ("full_name", "company", "email")
    list_filter = ("company",)


@admin.register(Reservation)
class ReservationAdmin(admin.ModelAdmin):
    list_display = (
        "customer",
        "room",
        "check_in",
        "check_out",
        "status",
        "guest_count",
    )
    list_filter = ("status", "room")
    search_fields = ("customer__full_name", "room__number")
    autocomplete_fields = ("customer", "room", "created_by", "updated_by")
    date_hierarchy = "check_in"


class InvoiceItemInline(admin.TabularInline):
    model = InvoiceItem
    extra = 0
    readonly_fields = ("net_amount", "tax_amount")


@admin.register(Invoice)
class InvoiceAdmin(admin.ModelAdmin):
    list_display = (
        "number",
        "reservation",
        "issue_date",
        "net_amount",
        "tax_amount",
        "gross_amount",
        "status",
    )
    list_filter = ("status", "issue_date")
    search_fields = ("number", "reservation__customer__full_name")
    inlines = [InvoiceItemInline]
    readonly_fields = ("net_amount", "tax_amount", "gross_amount")
