def landsync_navigation(request):
    """Small shared context for the authenticated shell without N+1 queries."""
    if not getattr(request.user, "is_authenticated", False):
        return {"shell_alerts": [], "shell_unread_alerts": 0}
    from notifications.models import Alert
    alerts = Alert.objects.select_related("project").filter(recipient=request.user, is_read=False)
    if request.user.is_superuser:
        alerts = Alert.objects.select_related("project").filter(is_read=False)
    return {"shell_alerts": alerts[:5], "shell_unread_alerts": alerts.count()}
