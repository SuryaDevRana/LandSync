from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from audit.models import AuditLog
from audit.services import record_event
from core.permissions import ROLE_DISTRICT_OFFICER, ROLE_NATIONAL_ADMIN, ROLE_STATE_OFFICER, ROLE_SUPER_ADMIN, has_any_role, scope_by_geography

from .forms import ProjectForm
from .models import Project


def _projects_for(user):
    return scope_by_geography(user, Project.objects.select_related("project_manager", "created_by"), "state", "district")


@login_required
def project_list(request):
    if not has_any_role(request.user, ROLE_SUPER_ADMIN, ROLE_NATIONAL_ADMIN, ROLE_STATE_OFFICER, ROLE_DISTRICT_OFFICER):
        return render(request, "errors/forbidden.html", status=403)
    queryset = _projects_for(request.user).filter(is_archived=False)
    search = request.GET.get("q", "").strip()
    if search:
        queryset = queryset.filter(Q(project_id__icontains=search) | Q(name__icontains=search) | Q(district__icontains=search))
    for field in ("status", "state", "district", "category"):
        if request.GET.get(field):
            queryset = queryset.filter(**{field: request.GET[field]})
    if request.GET.get("risk") == "high":
        queryset = queryset.filter(risk_score__gte=50)
    page = Paginator(queryset, 12).get_page(request.GET.get("page"))
    return render(request, "crud/list.html", {
        "title": "Projects", "subtitle": "Governed acquisition portfolio", "objects": page,
        "create_url": "projects:create", "search": search, "filter_choices": Project.Status.choices,
        "active_filter": request.GET.get("status", ""), "entity_name": "project",
    })


@login_required
def project_detail(request, pk):
    project = get_object_or_404(_projects_for(request.user), pk=pk)
    if project.is_archived and not has_any_role(request.user, ROLE_SUPER_ADMIN, ROLE_NATIONAL_ADMIN):
        raise Http404
    details = [
        ("Project ID", project.project_id), ("Category", project.get_category_display()), ("Location", f"{project.district}, {project.state}"),
        ("Status", project.get_status_display()), ("Progress", f"{project.progress_percentage}%"), ("Risk", f"{project.risk_score}/100 · {project.risk_category}"),
        ("Budget", f"₹{project.budget:,.2f}"), ("Target", project.target_completion_date or "Not set"),
    ]
    return render(request, "crud/detail.html", {"object": project, "title": project.name, "subtitle": project.project_id, "details": details, "edit_url": "projects:edit", "sections": [("Description", project.description or "No description provided."), ("Operational context", project.department or "Department not recorded.")]})


@login_required
def project_create(request):
    if not has_any_role(request.user, ROLE_SUPER_ADMIN, ROLE_NATIONAL_ADMIN, ROLE_STATE_OFFICER, ROLE_DISTRICT_OFFICER):
        return render(request, "errors/forbidden.html", status=403)
    form = ProjectForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        project = form.save(commit=False)
        project.created_by = request.user
        project.save()
        record_event(request=request, action=AuditLog.Action.CREATE, instance=project)
        messages.success(request, "Project created and recorded in the audit trail.")
        return redirect("projects:detail", pk=project.pk)
    return render(request, "crud/form.html", {"form": form, "title": "Create project", "subtitle": "Register a governed acquisition programme", "cancel_url": "projects:list"})


@login_required
def project_edit(request, pk):
    project = get_object_or_404(_projects_for(request.user), pk=pk, is_archived=False)
    if not has_any_role(request.user, ROLE_SUPER_ADMIN, ROLE_NATIONAL_ADMIN, ROLE_STATE_OFFICER, ROLE_DISTRICT_OFFICER):
        return render(request, "errors/forbidden.html", status=403)
    previous = {"status": project.status, "progress_percentage": project.progress_percentage, "risk_score": project.risk_score}
    form = ProjectForm(request.POST or None, instance=project)
    if request.method == "POST" and form.is_valid():
        project = form.save()
        record_event(request=request, action=AuditLog.Action.UPDATE, instance=project, previous_data=previous)
        messages.success(request, "Project updated.")
        return redirect("projects:detail", pk=project.pk)
    return render(request, "crud/form.html", {"form": form, "title": f"Edit {project.project_id}", "subtitle": project.name, "cancel_url": "projects:detail", "cancel_args": [project.pk]})


@require_POST
@login_required
def project_archive(request, pk):
    project = get_object_or_404(_projects_for(request.user), pk=pk)
    if not has_any_role(request.user, ROLE_SUPER_ADMIN, ROLE_NATIONAL_ADMIN):
        return render(request, "errors/forbidden.html", status=403)
    project.is_archived = True
    project.save(update_fields=("is_archived", "updated_at"))
    record_event(request=request, action=AuditLog.Action.ARCHIVE, instance=project, reason="Archived from project detail.")
    messages.success(request, "Project archived. It remains in the audit history.")
    return redirect("projects:list")
