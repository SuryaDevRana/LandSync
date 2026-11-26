from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.shortcuts import get_object_or_404, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from core.permissions import ROLE_NATIONAL_ADMIN, ROLE_SUPER_ADMIN, has_any_role

from .models import Alert


def _alerts_for(user):
    queryset = Alert.objects.select_related("project", "acquisition_case", "task", "recipient")
    if has_any_role(user, ROLE_SUPER_ADMIN, ROLE_NATIONAL_ADMIN):
        return queryset
    return queryset.filter(Q(recipient=user) | Q(recipient__isnull=True))


@login_required
def alert_center(request):
    alerts = _alerts_for(request.user)
    unread_count = alerts.filter(is_read=False).count()
    total_count = alerts.count()
    unread_only = request.GET.get("unread") == "1"
    if request.GET.get("priority"):
        alerts = alerts.filter(priority=request.GET["priority"])
    if unread_only:
        alerts = alerts.filter(is_read=False)
    return render(request, "notifications/center.html", {
        "alerts": alerts,
        "title": "Alert Center",
        "unread_count": unread_count,
        "total_count": total_count,
        "shown_count": alerts.count(),
        "unread_only": unread_only,
    })


@login_required
@require_POST
def mark_read(request, pk):
    alert = get_object_or_404(_alerts_for(request.user), pk=pk)
    alert.is_read, alert.read_at = True, timezone.now()
    alert.save(update_fields=("is_read", "read_at"))
    if request.headers.get("HX-Request"):
        return render(request, "notifications/partials/alert_row.html", {"alert": alert})
    return alert_center(request)


@login_required
@require_POST
def mark_all_read(request):
    _alerts_for(request.user).filter(is_read=False).update(is_read=True, read_at=timezone.now())
    if request.headers.get("HX-Request"):
        return render(request, "notifications/partials/unread_count.html", {"unread_count": 0})
    return alert_center(request)
