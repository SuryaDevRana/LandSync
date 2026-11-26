from django.conf import settings
from django.db import models


class UserProfile(models.Model):
    """Operational profile and geographic assignment for a Django user."""

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="landsync_profile")
    phone_number = models.CharField(max_length=24, blank=True)
    assigned_state = models.CharField(max_length=80, blank=True)
    assigned_district = models.CharField(max_length=80, blank=True)
    is_active_for_operations = models.BooleanField(default=True)
    preferred_notification_channel = models.CharField(
        max_length=20,
        choices=(("in_app", "In-app"), ("email", "Email")),
        default="in_app",
    )
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Profile for {self.user.get_username()}"

