from pathlib import Path

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

from acquisition.models import AcquisitionCase
from landowners.models import Landowner
from parcels.models import LandParcel
from projects.models import Project


def validate_document_file(file):
    allowed = {".pdf", ".png", ".jpg", ".jpeg", ".doc", ".docx"}
    suffix = Path(file.name).suffix.lower()
    if suffix not in allowed:
        raise ValidationError("Upload a PDF, image, DOC, or DOCX file.")
    if file.size > 10 * 1024 * 1024:
        raise ValidationError("Documents must be 10 MB or smaller.")


class VaultDocument(models.Model):
    class Category(models.TextChoices):
        OWNERSHIP = "ownership", "Ownership record"
        SURVEY = "survey", "Survey record"
        IDENTITY = "identity", "Identification document"
        NOTICE = "notice", "Acquisition notice"
        COMPENSATION = "compensation", "Compensation document"
        VERIFICATION = "verification", "Verification report"
        OBJECTION = "objection", "Objection document"
        APPROVAL = "approval", "Approval document"
        PAYMENT = "payment", "Payment receipt"
        OTHER = "other", "Other"

    class Status(models.TextChoices):
        UPLOADED = "uploaded", "Uploaded"
        UNDER_REVIEW = "under_review", "Under review"
        VERIFIED = "verified", "Verified"
        REJECTED = "rejected", "Rejected"
        MISSING = "missing", "Missing"

    title = models.CharField(max_length=180)
    file = models.FileField(upload_to="vault/%Y/%m/", validators=[validate_document_file])
    category = models.CharField(max_length=24, choices=Category.choices)
    project = models.ForeignKey(Project, null=True, blank=True, on_delete=models.CASCADE, related_name="vault_documents")
    parcel = models.ForeignKey(LandParcel, null=True, blank=True, on_delete=models.CASCADE, related_name="vault_documents")
    landowner = models.ForeignKey(Landowner, null=True, blank=True, on_delete=models.CASCADE, related_name="vault_documents")
    acquisition_case = models.ForeignKey(AcquisitionCase, null=True, blank=True, on_delete=models.CASCADE, related_name="vault_documents")
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.UPLOADED)
    version = models.PositiveSmallIntegerField(default=1)
    verification_notes = models.TextField(blank=True)
    uploaded_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="uploaded_vault_documents")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-created_at",)
        indexes = [models.Index(fields=("status", "category")), models.Index(fields=("project",)), models.Index(fields=("parcel",))]

    def clean(self):
        if not any((self.project_id, self.parcel_id, self.landowner_id, self.acquisition_case_id)):
            raise ValidationError("Link the document to at least one platform record.")

    def __str__(self):
        return self.title
