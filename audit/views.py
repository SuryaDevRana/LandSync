import csv

from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, render

from core.permissions import ROLE_AUDITOR, ROLE_NATIONAL_ADMIN, ROLE_SUPER_ADMIN, has_any_role

from .models import AuditLog


@login_required
def audit_list(request):
    if not has_any_role(request.user, ROLE_SUPER_ADMIN, ROLE_NATIONAL_ADMIN, ROLE_AUDITOR):
        return render(request, "errors/forbidden.html", status=403)
    logs = AuditLog.objects.select_related("user")
    for field in ("action", "model_name"):
        if request.GET.get(field):
            logs = logs.filter(**{field: request.GET[field]})
    return render(request, "audit/list.html", {"logs": Paginator(logs, 25).get_page(request.GET.get("page"))})


@login_required
def audit_export(request):
    if not has_any_role(request.user, ROLE_SUPER_ADMIN, ROLE_NATIONAL_ADMIN, ROLE_AUDITOR):
        return render(request, "errors/forbidden.html", status=403)
    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = 'attachment; filename="landsync-audit-trail.csv"'
    writer = csv.writer(response)
    writer.writerow(("Timestamp", "User", "Role", "Action", "Entity", "Record ID", "Reason", "IP address"))
    for log in AuditLog.objects.select_related("user"):
        writer.writerow((log.created_at.isoformat(), log.user, log.role, log.action, log.model_name, log.record_id, log.reason, log.ip_address or ""))
    return response
