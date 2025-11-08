from django.contrib.auth.models import Group, Permission
from django.core.management.base import BaseCommand

BASE_VIEW_PERMISSIONS = (
    "core.view_room",
    "core.view_customer",
    "core.view_reservation",
    "core.view_invoice",
)

ROLE_DEFINITIONS = {
    "Rezeption": BASE_VIEW_PERMISSIONS
    + (
        "core.can_manage_rooms",
        "core.can_manage_customers",
        "core.can_manage_reservations",
    ),
    "Buchhaltung": BASE_VIEW_PERMISSIONS
    + (
        "core.can_manage_invoices",
    ),
    "Admin": BASE_VIEW_PERMISSIONS
    + (
        "core.can_manage_rooms",
        "core.can_manage_customers",
        "core.can_manage_reservations",
        "core.can_manage_invoices",
        "auth.add_user",
        "auth.change_user",
        "auth.delete_user",
        "auth.view_user",
    ),
}


class Command(BaseCommand):
    help = "Erstellt Standard-Rollen (Rezeption, Buchhaltung, Admin) und weist Berechtigungen zu."

    def handle(self, *args, **options):
        for role_name, perm_labels in ROLE_DEFINITIONS.items():
            group, created = Group.objects.get_or_create(name=role_name)
            permissions = []
            for label in perm_labels:
                app_label, codename = label.split(".", 1)
                try:
                    permission = Permission.objects.get(
                        content_type__app_label=app_label,
                        codename=codename,
                    )
                except Permission.DoesNotExist:
                    self.stdout.write(
                        self.style.WARNING(
                            f"Berechtigung {label} existiert noch nicht und wurde uebersprungen."
                        )
                    )
                    continue
                permissions.append(permission)
            group.permissions.set(permissions)
            action = "erstellt" if created else "aktualisiert"
            self.stdout.write(
                self.style.SUCCESS(
                    f"Rolle '{role_name}' wurde {action} (Berechtigungen: {len(permissions)})."
                )
            )
