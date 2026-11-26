from django.contrib.auth.models import Group, Permission
from django.core.management.base import BaseCommand


ROLE_PERMISSIONS = {
    "SUPER_ADMIN": None,
    "NATIONAL_ADMIN": ["view", "add", "change"],
    "STATE_OFFICER": ["view", "add", "change"],
    "DISTRICT_OFFICER": ["view", "add", "change"],
    "LAND_VERIFICATION_OFFICER": ["view", "change"],
    "FINANCE_OFFICER": ["view", "add", "change"],
    "AUDITOR": ["view"],
    "CITIZEN": ["view"],
}


class Command(BaseCommand):
    help = "Creates LANDSYNC Django Groups and attaches model permissions."

    def handle(self, *args, **options):
        all_permissions = Permission.objects.all()
        for role, actions in ROLE_PERMISSIONS.items():
            group, _ = Group.objects.get_or_create(name=role)
            if actions is None:
                permissions = all_permissions
            else:
                permissions = all_permissions.filter(codename__regex=r"^(%s)_" % "|".join(actions))
            group.permissions.set(permissions)
            self.stdout.write(self.style.SUCCESS(f"Configured {role}"))
