from django.conf import settings
from django.db import models
from django.utils import timezone

from landowners.models import Landowner
from parcels.models import LandParcel
from projects.models import Project


class AcquisitionCase(models.Model):
    class Stage(models.TextChoices):
        PROJECT_REGISTRATION = "project_registration", "Project registration"
        LAND_IDENTIFICATION = "land_identification", "Land identification"
        SURVEY = "survey", "Survey"
        OWNERSHIP_VERIFICATION = "ownership_verification", "Ownership verification"
        DOCUMENT_VERIFICATION = "document_verification", "Document verification"
        NOTIFICATION = "notification", "Acquisition notification"
        OBJECTIONS = "objections", "Objection management"
        COMPENSATION_ASSESSMENT = "compensation_assessment", "Compensation assessment"
        COMPENSATION_APPROVAL = "compensation_approval", "Compensation approval"
        PAYMENT = "payment", "Payment processing"
        POSSESSION = "possession", "Possession"
        CLOSURE = "closure", "Record closure"

    class Status(models.TextChoices):
        NOT_STARTED = "not_started", "Not started"
        IN_PROGRESS = "in_progress", "In progress"
        ON_HOLD = "on_hold", "On hold"
        COMPLETED = "completed", "Completed"
        CANCELLED = "cancelled", "Cancelled"

    case_id = models.CharField(max_length=40, unique=True, editable=False)
    project = models.ForeignKey(Project, on_delete=models.PROTECT, related_name="acquisition_cases")
    parcel = models.OneToOneField(LandParcel, on_delete=models.PROTECT, related_name="acquisition_case")
    landowner = models.ForeignKey(Landowner, on_delete=models.PROTECT, related_name="acquisition_cases")
    current_stage = models.CharField(max_length=32, choices=Stage.choices, default=Stage.PROJECT_REGISTRATION)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.NOT_STARTED)
    assigned_officer = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="assigned_acquisition_cases")
    due_date = models.DateField(null=True, blank=True)
    remarks = models.TextField(blank=True)
    is_archived = models.BooleanField(default=False)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="created_acquisition_cases")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("-updated_at",)
        indexes = [models.Index(fields=("project", "status")), models.Index(fields=("current_stage",)), models.Index(fields=("due_date",))]

    def save(self, *args, **kwargs):
        if not self.case_id:
            stamp = timezone.localdate().strftime("%Y")
            next_number = AcquisitionCase.objects.filter(case_id__startswith=f"ACQ-{stamp}-").count() + 1
            self.case_id = f"ACQ-{stamp}-{next_number:05d}"
        super().save(*args, **kwargs)

    @property
    def state(self):
        return self.parcel.state

    @property
    def district(self):
        return self.parcel.district

    def __str__(self):
        return self.case_id


class Objection(models.Model):
    class Category(models.TextChoices):
        OWNERSHIP = "ownership", "Ownership"
        VALUATION = "valuation", "Valuation"
        BOUNDARY = "boundary", "Boundary"
        NOTICE = "notice", "Notice"
        OTHER = "other", "Other"

    class Status(models.TextChoices):
        SUBMITTED = "submitted", "Submitted"
        UNDER_REVIEW = "under_review", "Under review"
        INFORMATION_REQUIRED = "information_required", "Additional information required"
        RESOLVED = "resolved", "Resolved"
        REJECTED = "rejected", "Rejected"
        CLOSED = "closed", "Closed"

    objection_id = models.CharField(max_length=40, unique=True, editable=False)
    acquisition_case = models.ForeignKey(AcquisitionCase, on_delete=models.CASCADE, related_name="objections")
    landowner = models.ForeignKey(Landowner, on_delete=models.PROTECT, related_name="objections")
    category = models.CharField(max_length=24, choices=Category.choices)
    description = models.TextField()
    submitted_date = models.DateField(default=timezone.localdate)
    assigned_officer = models.ForeignKey(settings.AUTH_USER_MODEL, blank=True, null=True, on_delete=models.SET_NULL, related_name="assigned_objections")
    status = models.CharField(max_length=32, choices=Status.choices, default=Status.SUBMITTED)
    resolution = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("-submitted_date",)
        indexes = [models.Index(fields=("status", "submitted_date")), models.Index(fields=("acquisition_case",))]

    def save(self, *args, **kwargs):
        if not self.objection_id:
            self.objection_id = f"OBJ-{timezone.localdate():%Y}-{Objection.objects.count() + 1:05d}"
        super().save(*args, **kwargs)

    def __str__(self):
        return self.objection_id


class ApprovalRequest(models.Model):
    class Decision(models.TextChoices):
        PENDING = "pending", "Pending"
        APPROVED = "approved", "Approved"
        REJECTED = "rejected", "Rejected"

    acquisition_case = models.ForeignKey(AcquisitionCase, on_delete=models.CASCADE, related_name="approvals")
    title = models.CharField(max_length=180)
    requested_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="requested_approvals")
    approver = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="assigned_approvals")
    decision = models.CharField(max_length=16, choices=Decision.choices, default=Decision.PENDING)
    reason = models.TextField(blank=True)
    decided_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [models.Index(fields=("decision", "approver")), models.Index(fields=("acquisition_case",))]

    def __str__(self):
        return self.title
