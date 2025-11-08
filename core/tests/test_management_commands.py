from django.contrib.auth.models import Group
from django.core.management import call_command
from django.test import TestCase

from core.management.commands.bootstrap_roles import ROLE_DEFINITIONS


class BootstrapRolesCommandTests(TestCase):
    def test_command_creates_groups_with_permissions(self):
        call_command("bootstrap_roles")
        for role_name, perm_labels in ROLE_DEFINITIONS.items():
            group = Group.objects.get(name=role_name)
            assigned = {
                f"{perm.content_type.app_label}.{perm.codename}" for perm in group.permissions.all()
            }
            self.assertTrue(assigned.issuperset(set(perm_labels)))

    def test_command_is_idempotent(self):
        call_command("bootstrap_roles")
        initial_counts = {
            role: Group.objects.get(name=role).permissions.count()
            for role in ROLE_DEFINITIONS
        }
        call_command("bootstrap_roles")
        for role, expected in initial_counts.items():
            self.assertEqual(
                Group.objects.get(name=role).permissions.count(),
                expected,
            )
