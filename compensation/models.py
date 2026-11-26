from django.conf import settings
from django.db import models
from django.utils import timezone

from acquisition.models import AcquisitionCase
from landowners.models import Landowner
from parcels.models import LandParcel


class CompensationRecord(models.Model):
    class Status(models.TextChoices):
        ASSESSMENT_PENDING = "assessment_pending", "Assessment pending"
        UNDER_REVIEW = "under_review", "Under review"
        APPROVED = "approved", "Approved"
        REJECTED = "rejected", "Rejected"
        PAYMENT_PROCESSING = "payment_processing", "Payment processing"
        PAID = "paid", "Paid"
        ON_HOLD = "on_hold", "On hold"

    compensation_id = models.CharField(max_length=40, unique=True, editable=False)
    acquisition_case = models.OneToOneField(AcquisitionCase, on_delete=models.PROTECT, related_name="compensation")
    parcel = models.ForeignKey(LandParcel, on_delete=models.PROTECT, related_name="compensation_records")
    landowner = models.ForeignKey(Landowner, on_delete=models.PROTECT, related_name="compensation_records")
    assessed_value = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    compensation_amount = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    calculation_breakdown = models.JSONField(default=dict, blank=True)
    assessment_date = models.DateField(null=True, blank=True)
    approval_status = models.CharField(max_length=24, choices=Status.choices, default=Status.ASSESSMENT_PENDING)
    payment_status = models.CharField(max_length=24, choices=Status.choices, default=Status.ASSESSMENT_PENDING)
    payment_reference = models.CharField(max_length=100, blank=True)
    payment_date = models.DateField(null=True, blank=True)
    finance_officer = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="managed_compensations")
    remarks = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("-updated_at",)
        indexes = [models.Index(fields=("approval_status",)), models.Index(fields=("payment_status",))]

    def save(self, *args, **kwargs):
        if not self.compensation_id:
            self.compensation_id = f"CMP-{timezone.localdate():%Y}-{CompensationRecord.objects.count() + 1:05d}"
        super().save(*args, **kwargs)

    def __str__(self):
        return self.compensation_id
