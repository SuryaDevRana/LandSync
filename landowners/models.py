from django.conf import settings
from django.db import models


class Landowner(models.Model):
    class VerificationStatus(models.TextChoices):
        PENDING = "pending", "Pending"
        VERIFIED = "verified", "Verified"
        FAILED = "failed", "Failed"

    class Channel(models.TextChoices):
        SMS = "sms", "SMS"
        EMAIL = "email", "Email"
        IN_APP = "in_app", "In-app"
        POST = "post", "Postal notice"

    landowner_id = models.CharField(max_length=32, unique=True)
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        blank=True,
        null=True,
        on_delete=models.SET_NULL,
        related_name="landowner_record",
    )
    full_name = models.CharField(max_length=160)
    contact_number = models.CharField(max_length=24, blank=True)
    email = models.EmailField(blank=True)
    address = models.TextField(blank=True)
    state = models.CharField(max_length=80)
    district = models.CharField(max_length=80)
    village = models.CharField(max_length=100, blank=True)
    verification_status = models.CharField(max_length=16, choices=VerificationStatus.choices, default=VerificationStatus.PENDING)
    preferred_notification_channel = models.CharField(max_length=16, choices=Channel.choices, default=Channel.IN_APP)
    is_archived = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("full_name",)
        indexes = [models.Index(fields=("state", "district")), models.Index(fields=("verification_status",))]

    def __str__(self):
        return f"{self.landowner_id} · {self.full_name}"
