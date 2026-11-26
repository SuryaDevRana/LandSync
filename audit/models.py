from django.conf import settings
from django.db import models


class AuditLog(models.Model):
    class Action(models.TextChoices):
        CREATE = "create", "Create"
        UPDATE = "update", "Update"
        ARCHIVE = "archive", "Archive"
        APPROVE = "approve", "Approve"
        REJECT = "reject", "Reject"
        ASSIGN = "assign", "Assign"
        UPLOAD = "upload", "Upload"
        STATUS_CHANGE = "status_change", "Status change"
        PERMISSION_CHANGE = "permission_change", "Permission change"
        DOWNLOAD = "download", "Download"

    user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="landsync_audit_events")
    role = models.CharField(max_length=40, blank=True)
    action = models.CharField(max_length=24, choices=Action.choices)
    model_name = models.CharField(max_length=100)
    record_id = models.CharField(max_length=100)
    previous_data = models.JSONField(default=dict, blank=True)
    new_data = models.JSONField(default=dict, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    reason = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-created_at",)
        indexes = [models.Index(fields=("model_name", "record_id")), models.Index(fields=("action", "created_at")), models.Index(fields=("user", "created_at"))]

    def __str__(self):
        return f"{self.get_action_display()} {self.model_name}#{self.record_id}"
