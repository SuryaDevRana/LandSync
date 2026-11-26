from django.conf import settings
from django.db import models
from django.utils import timezone

from acquisition.models import AcquisitionCase
from projects.models import Project


class WorkflowTask(models.Model):
    """A work item; the complete acquisition stage model follows in phase five."""

    class TaskType(models.TextChoices):
        VERIFICATION = "verification", "Verification"
        APPROVAL = "approval", "Approval"
        COMPENSATION = "compensation", "Compensation"
        SURVEY = "survey", "Survey"
        GENERAL = "general", "General"

    class Status(models.TextChoices):
        NOT_STARTED = "not_started", "Not started"
        IN_PROGRESS = "in_progress", "In progress"
        UNDER_REVIEW = "under_review", "Under review"
        COMPLETED = "completed", "Completed"
        BLOCKED = "blocked", "Blocked"

    class Priority(models.TextChoices):
        LOW = "low", "Low"
        MEDIUM = "medium", "Medium"
        HIGH = "high", "High"
        CRITICAL = "critical", "Critical"

    title = models.CharField(max_length=180)
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="workflow_tasks")
    acquisition_case = models.ForeignKey(AcquisitionCase, null=True, blank=True, on_delete=models.CASCADE, related_name="tasks")
    workflow_stage = models.ForeignKey("WorkflowStage", null=True, blank=True, on_delete=models.CASCADE, related_name="tasks")
    task_type = models.CharField(max_length=24, choices=TaskType.choices, default=TaskType.GENERAL)
    status = models.CharField(max_length=24, choices=Status.choices, default=Status.NOT_STARTED)
    priority = models.CharField(max_length=16, choices=Priority.choices, default=Priority.MEDIUM)
    description = models.TextField(blank=True)
    due_date = models.DateTimeField(null=True, blank=True)
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="assigned_landsync_tasks",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["due_date", "-created_at"]
        indexes = [
            models.Index(fields=["status", "due_date"]),
            models.Index(fields=["task_type", "status"]),
            models.Index(fields=["assigned_to", "status"]),
        ]

    def __str__(self):
        return self.title

    def complete(self):
        self.status = self.Status.COMPLETED
        self.completed_at = timezone.now()
        self.save(update_fields=("status", "completed_at", "updated_at"))


class WorkflowStage(models.Model):
    class Status(models.TextChoices):
        NOT_STARTED = "not_started", "Not started"
        PENDING = "pending", "Pending"
        IN_PROGRESS = "in_progress", "In progress"
        UNDER_REVIEW = "under_review", "Under review"
        APPROVED = "approved", "Approved"
        REJECTED = "rejected", "Rejected"
        COMPLETED = "completed", "Completed"
        BLOCKED = "blocked", "Blocked"
        OVERDUE = "overdue", "Overdue"

    acquisition_case = models.ForeignKey(AcquisitionCase, on_delete=models.CASCADE, related_name="workflow_stages")
    order = models.PositiveSmallIntegerField()
    stage_name = models.CharField(max_length=40, choices=AcquisitionCase.Stage.choices)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.NOT_STARTED)
    assigned_officer = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="assigned_workflow_stages")
    start_date = models.DateField(null=True, blank=True)
    due_date = models.DateField(null=True, blank=True)
    completion_date = models.DateField(null=True, blank=True)
    required_document_categories = models.JSONField(default=list, blank=True)
    comments = models.TextField(blank=True)
    rejection_reason = models.TextField(blank=True)
    approved_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="approved_workflow_stages")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = (("acquisition_case", "order"), ("acquisition_case", "stage_name"))
        ordering = ("acquisition_case", "order")
        indexes = [models.Index(fields=("status", "due_date")), models.Index(fields=("assigned_officer", "status"))]

    def __str__(self):
        return f"{self.acquisition_case.case_id} · {self.get_stage_name_display()}"


class TaskComment(models.Model):
    task = models.ForeignKey(WorkflowTask, on_delete=models.CASCADE, related_name="comments")
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    body = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("created_at",)

