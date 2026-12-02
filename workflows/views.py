from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from audit.models import AuditLog
from audit.services import record_event
from projects.models import Project
from acquisition.models import AcquisitionCase
from core.permissions import ROLE_DISTRICT_OFFICER, ROLE_NATIONAL_ADMIN, ROLE_STATE_OFFICER, ROLE_SUPER_ADMIN, has_any_role, scope_by_geography

from .forms import TaskCommentForm, TaskUpdateForm
from .models import WorkflowStage, WorkflowTask
from .services import complete_stage, missing_documents


WORKFLOW_ROLES = (ROLE_SUPER_ADMIN, ROLE_NATIONAL_ADMIN, ROLE_STATE_OFFICER, ROLE_DISTRICT_OFFICER)


def _can_access_case(user, case):
    if not has_any_role(user, *WORKFLOW_ROLES):
        return False
    return scope_by_geography(
        user,
        AcquisitionCase.objects.filter(pk=case.pk),
        state_field="parcel__state",
        district_field="parcel__district",
    ).exists()


def _can_access_task(user, task):
    if not has_any_role(user, *WORKFLOW_ROLES):
        return False
    if task.acquisition_case_id:
        return _can_access_case(user, task.acquisition_case)
    return scope_by_geography(
        user,
        Project.objects.filter(pk=task.project_id),
        state_field="state",
        district_field="district",
    ).exists()


@login_required
def my_work(request):
    tasks = scope_by_geography(
        request.user,
        WorkflowTask.objects.select_related("project", "acquisition_case", "workflow_stage", "assigned_to"),
        state_field="project__state",
        district_field="project__district",
    ).filter(assigned_to=request.user).exclude(status=WorkflowTask.Status.COMPLETED)
    return render(request, "workflows/my_work.html", {"tasks": Paginator(tasks, 15).get_page(request.GET.get("page")), "title": "My work", "subtitle": "Assigned operational tasks and required action"})


@login_required
def task_detail(request, pk):
    task = get_object_or_404(WorkflowTask.objects.select_related("project", "acquisition_case", "workflow_stage", "assigned_to"), pk=pk)
    if not _can_access_task(request.user, task):
        return render(request, "errors/forbidden.html", status=403)
    if task.assigned_to_id not in (None, request.user.pk) and not has_any_role(request.user, ROLE_SUPER_ADMIN, ROLE_NATIONAL_ADMIN):
        return render(request, "errors/forbidden.html", status=403)
    update_form = TaskUpdateForm(request.POST or None, instance=task, prefix="task", user=request.user)
    comment_form = TaskCommentForm(request.POST or None, prefix="comment")
    if request.method == "POST" and "task-status" in request.POST and update_form.is_valid():
        previous = {"status": task.status, "priority": task.priority}
        task = update_form.save()
        record_event(request=request, action=AuditLog.Action.STATUS_CHANGE, instance=task, previous_data=previous)
        messages.success(request, "Task updated.")
        return redirect("workflows:task_detail", pk=task.pk)
    if request.method == "POST" and "comment-body" in request.POST and comment_form.is_valid():
        comment = comment_form.save(commit=False)
        comment.task, comment.author = task, request.user
        comment.save()
        record_event(request=request, action=AuditLog.Action.UPDATE, instance=task, reason="Task comment added.")
        return redirect("workflows:task_detail", pk=task.pk)
    return render(request, "workflows/task_detail.html", {"task": task, "update_form": update_form, "comment_form": comment_form})


@login_required
@require_POST
def stage_complete(request, pk):
    stage = get_object_or_404(WorkflowStage.objects.select_related("acquisition_case__project"), pk=pk)
    if not _can_access_case(request.user, stage.acquisition_case):
        return render(request, "errors/forbidden.html", status=403)
    if stage.assigned_officer_id and stage.assigned_officer_id != request.user.pk and not has_any_role(request.user, ROLE_SUPER_ADMIN, ROLE_NATIONAL_ADMIN):
        return render(request, "errors/forbidden.html", status=403)
    try:
        next_stage = complete_stage(stage, request.user, comments=request.POST.get("comments", ""))
    except ValidationError as error:
        messages.error(request, error.message)
    else:
        record_event(request=request, action=AuditLog.Action.APPROVE, instance=stage)
        messages.success(request, "Workflow stage completed." if next_stage else "Workflow completed and record closed.")
    return redirect("acquisition:detail", pk=stage.acquisition_case.pk)


@login_required
def stage_readiness(request, pk):
    """HTMX partial: show the true document prerequisites before a transition."""
    stage = get_object_or_404(WorkflowStage.objects.select_related("acquisition_case"), pk=pk)
    if not _can_access_case(request.user, stage.acquisition_case):
        return render(request, "errors/forbidden.html", status=403)
    return render(request, "workflows/partials/stage_readiness.html", {"stage": stage, "missing": missing_documents(stage)})
