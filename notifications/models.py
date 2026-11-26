from django.conf import settings
from django.db import models

from acquisition.models import AcquisitionCase
from projects.models import Project
from workflows.models import WorkflowTask


class Alert(models.Model):
    """A persistent platform alert; delivery channels are added with automation."""

    class Category(models.TextChoices):
        DEADLINE = "deadline", "Deadline approaching"
        OVERDUE = "overdue", "Overdue"
        APPROVAL = "approval", "Approval pending"
        DOCUMENT = "document", "Missing document"
        VERIFICATION = "verification", "Verification failed"
        COMPENSATION = "compensation", "Compensation pending"
        PAYMENT = "payment", "Payment completed"
        OBJECTION = "objection", "Objection received"
        RISK = "risk", "Risk elevated"
        WORKFLOW = "workflow", "Workflow blocked"

    class Priority(models.TextChoices):
        LOW = "low", "Low"
        MEDIUM = "medium", "Medium"
        HIGH = "high", "High"
        CRITICAL = "critical", "Critical"

    title = models.CharField(max_length=180)
    description = models.TextField(blank=True)
    category = models.CharField(max_length=24, choices=Category.choices)
    priority = models.CharField(max_length=16, choices=Priority.choices, default=Priority.MEDIUM)
    project = models.ForeignKey(Project, null=True, blank=True, on_delete=models.CASCADE, related_name="alerts")
    acquisition_case = models.ForeignKey(AcquisitionCase, null=True, blank=True, on_delete=models.CASCADE, related_name="alerts")
    task = models.ForeignKey(WorkflowTask, null=True, blank=True, on_delete=models.CASCADE, related_name="alerts")
    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        related_name="landsync_alerts",
    )
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    read_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["is_read", "-created_at"]
        indexes = [
            models.Index(fields=["recipient", "is_read"]),
            models.Index(fields=["priority", "created_at"]),
            models.Index(fields=["category"]),
        ]

    def __str__(self):
        return self.title

