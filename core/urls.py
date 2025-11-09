from django.contrib.auth import views as auth_views
from django.urls import path

from .views import (
    CustomerCreateView,
    CustomerDeleteView,
    CustomerListView,
    CustomerUpdateView,
    InvoiceDetailView,
    InvoiceGenerateView,
    InvoiceListView,
    InvoicePDFView,
    DashboardView,
    ReservationCreateView,
    ReservationCreateViewCRUD,
    ReservationDeleteView,
    ReservationListView,
    ReservationUpdateView,
    RoomCreateView,
    RoomDeleteView,
    RoomListView,
    RoomUpdateView,
)

app_name = "core"

urlpatterns = [
    path(
        "login/",
        auth_views.LoginView.as_view(
            template_name="registration/login.html",
            redirect_authenticated_user=True,
        ),
        name="login",
    ),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("", DashboardView.as_view(), name="dashboard"),
    path("reservations/create/", ReservationCreateView.as_view(), name="reservation_create"),
    path("rooms/", RoomListView.as_view(), name="rooms_list"),
    path("rooms/create/", RoomCreateView.as_view(), name="rooms_create"),
    path("rooms/<int:pk>/edit/", RoomUpdateView.as_view(), name="rooms_edit"),
    path("rooms/<int:pk>/delete/", RoomDeleteView.as_view(), name="rooms_delete"),
    path("customers/", CustomerListView.as_view(), name="customers_list"),
    path("customers/create/", CustomerCreateView.as_view(), name="customers_create"),
    path("customers/<int:pk>/edit/", CustomerUpdateView.as_view(), name="customers_edit"),
    path("customers/<int:pk>/delete/", CustomerDeleteView.as_view(), name="customers_delete"),
    path("manage/reservations/", ReservationListView.as_view(), name="reservations_list"),
    path("manage/reservations/create/", ReservationCreateViewCRUD.as_view(), name="reservations_create"),
    path("manage/reservations/<int:pk>/edit/", ReservationUpdateView.as_view(), name="reservations_edit"),
    path("manage/reservations/<int:pk>/delete/", ReservationDeleteView.as_view(), name="reservations_delete"),
    path("reservations/<int:pk>/invoice/", InvoiceGenerateView.as_view(), name="invoice_generate"),
    path("invoices/", InvoiceListView.as_view(), name="invoice_list"),
    path("invoices/<int:pk>/", InvoiceDetailView.as_view(), name="invoice_detail"),
    path("invoices/<int:pk>/pdf/", InvoicePDFView.as_view(), name="invoice_pdf"),
]
