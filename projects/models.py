from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class Project(models.Model):
    """A delivery programme that needs land acquisition monitoring."""

    class Category(models.TextChoices):
        HIGHWAY = "highway", "Highway"
        RAILWAY = "railway", "Railway"
        METRO = "metro", "Metro"
        AIRPORT = "airport", "Airport"
        INDUSTRIAL = "industrial", "Industrial corridor"
        ENERGY = "energy", "Energy"
        IRRIGATION = "irrigation", "Irrigation"
        URBAN = "urban", "Urban development"
        INFRASTRUCTURE = "infrastructure", "Public infrastructure"
        OTHER = "other", "Other"

    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        PLANNING = "planning", "Planning"
        INITIATED = "initiated", "Acquisition initiated"
        IN_PROGRESS = "in_progress", "In progress"
        ON_HOLD = "on_hold", "On hold"
        COMPLETED = "completed", "Completed"
        CANCELLED = "cancelled", "Cancelled"

    project_id = models.CharField(max_length=32, unique=True)
    name = models.CharField(max_length=180)
    description = models.TextField(blank=True)
    category = models.CharField(max_length=32, choices=Category.choices, default=Category.INFRASTRUCTURE)
    state = models.CharField(max_length=80)
    district = models.CharField(max_length=80)
    location = models.CharField(max_length=180, blank=True)
    department = models.CharField(max_length=120, blank=True)
    project_manager = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        blank=True,
        null=True,
        on_delete=models.SET_NULL,
        related_name="managed_landsync_projects",
    )
    status = models.CharField(max_length=32, choices=Status.choices, default=Status.DRAFT)
    start_date = models.DateField(null=True, blank=True)
    target_completion_date = models.DateField(null=True, blank=True)
    budget = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    estimated_land_area = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    progress_percentage = models.PositiveSmallIntegerField(default=0, validators=[MinValueValidator(0), MaxValueValidator(100)])
    risk_score = models.PositiveSmallIntegerField(default=0, validators=[MinValueValidator(0), MaxValueValidator(100)])
    is_demo = models.BooleanField(
        default=False,
        help_text="Marks fictional seed data so it is never mistaken for an official record.",
    )
    is_archived = models.BooleanField(default=False)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        blank=True,
        null=True,
        on_delete=models.SET_NULL,
        related_name="created_projects",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["is_archived", "-updated_at"]
        indexes = [
            models.Index(fields=["status", "state"]),
            models.Index(fields=["district"]),
            models.Index(fields=["risk_score"]),
        ]

    def __str__(self):
        return f"{self.project_id} · {self.name}"

    @property
    def risk_category(self):
        if self.risk_score >= 75:
            return "Critical"
        if self.risk_score >= 50:
            return "High"
        if self.risk_score >= 30:
            return "Moderate"
        return "Low"

