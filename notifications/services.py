"""Notification creation with duplicate protection for scheduled automation."""
from django.utils import timezone

from .models import Alert


def create_alert(*, title, category, priority="medium", project=None, acquisition_case=None, task=None, recipient=None, description="", dedupe_key=None):
    """Create an alert unless an equivalent unread signal already exists today."""
    queryset = Alert.objects.filter(title=title, is_read=False, created_at__date=timezone.localdate())
    if recipient:
        queryset = queryset.filter(recipient=recipient)
    if task:
        queryset = queryset.filter(task=task)
    if dedupe_key and queryset.exists():
        return queryset.first(), False
    return Alert.objects.get_or_create(
        title=title,
        project=project,
        acquisition_case=acquisition_case,
        task=task,
        recipient=recipient,
        is_read=False,
        defaults={"category": category, "priority": priority, "description": description},
    )
