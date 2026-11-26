from django.db import models

from projects.models import Project


class LandParcel(models.Model):
    """A lightweight parcel record used by the initial portfolio dashboard."""

    class VerificationStatus(models.TextChoices):
        PENDING = "pending", "Pending"
        IN_REVIEW = "in_review", "In review"
        VERIFIED = "verified", "Verified"
        FAILED = "failed", "Failed"

    class AcquisitionStatus(models.TextChoices):
        NOT_STARTED = "not_started", "Not started"
        PENDING = "pending", "Pending"
        IN_PROGRESS = "in_progress", "In progress"
        COMPLETED = "completed", "Completed"
        DELAYED = "delayed", "Delayed"

    class LandType(models.TextChoices):
        AGRICULTURAL = "agricultural", "Agricultural"
        RESIDENTIAL = "residential", "Residential"
        COMMERCIAL = "commercial", "Commercial"
        INDUSTRIAL = "industrial", "Industrial"
        GOVERNMENT = "government", "Government"
        MIXED = "mixed", "Mixed use"
        OTHER = "other", "Other"

    class CompensationStatus(models.TextChoices):
        PENDING = "pending", "Pending"
        ASSESSED = "assessed", "Assessed"
        APPROVED = "approved", "Approved"
        PAID = "paid", "Paid"

    parcel_id = models.CharField(max_length=32, unique=True)
    survey_number = models.CharField(max_length=80)
    project = models.ForeignKey(Project, on_delete=models.PROTECT, related_name="parcels")
    state = models.CharField(max_length=80)
    district = models.CharField(max_length=80)
    village = models.CharField(max_length=100, blank=True)
    tehsil = models.CharField(max_length=100, blank=True)
    area = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    area_unit = models.CharField(max_length=16, default="hectare")
    land_type = models.CharField(max_length=24, choices=LandType.choices, default=LandType.AGRICULTURAL)
    land_use = models.CharField(max_length=120, blank=True)
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    geojson_boundary = models.JSONField(blank=True, null=True)
    ownership_status = models.CharField(max_length=24, default="unverified")
    verification_status = models.CharField(
        max_length=24, choices=VerificationStatus.choices, default=VerificationStatus.PENDING
    )
    acquisition_status = models.CharField(
        max_length=24, choices=AcquisitionStatus.choices, default=AcquisitionStatus.NOT_STARTED
    )
    compensation_status = models.CharField(max_length=24, choices=CompensationStatus.choices, default=CompensationStatus.PENDING)
    risk_level = models.CharField(max_length=16, default="low")
    assigned_officer = models.ForeignKey(
        "auth.User", blank=True, null=True, on_delete=models.SET_NULL, related_name="assigned_landsync_parcels"
    )
    registration_date = models.DateField(null=True, blank=True)
    remarks = models.TextField(blank=True)
    owners = models.ManyToManyField("landowners.Landowner", blank=True, related_name="parcels")
    is_archived = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["parcel_id"]
        indexes = [
            models.Index(fields=["project", "verification_status"]),
            models.Index(fields=["state", "district"]),
            models.Index(fields=["acquisition_status"]),
        ]

    def __str__(self):
        return f"{self.parcel_id} · {self.survey_number}"

