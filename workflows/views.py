from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from audit.models import AuditLog
from audit.services import record_event
from core.permissions import ROLE_DISTRICT_OFFICER, ROLE_NATIONAL_ADMIN, ROLE_STATE_OFFICER, ROLE_SUPER_ADMIN, has_any_role

from .forms import TaskCommentForm, TaskUpdateForm
from .models import WorkflowStage, WorkflowTask
from .services import complete_stage, missing_documents


@login_required
def my_work(request):
    tasks = WorkflowTask.objects.select_related("project", "acquisition_case", "workflow_stage", "assigned_to").filter(assigned_to=request.user).exclude(status=WorkflowTask.Status.COMPLETED)
    return render(request, "workflows/my_work.html", {"tasks": Paginator(tasks, 15).get_page(request.GET.get("page")), "title": "My work", "subtitle": "Assigned operational tasks and required action"})


@login_required
def task_detail(request, pk):
    task = get_object_or_404(WorkflowTask.objects.select_related("project", "acquisition_case", "workflow_stage", "assigned_to"), pk=pk)
    if task.assigned_to_id not in (None, request.user.pk) and not has_any_role(request.user, ROLE_SUPER_ADMIN, ROLE_NATIONAL_ADMIN, ROLE_STATE_OFFICER, ROLE_DISTRICT_OFFICER):
        return render(request, "errors/forbidden.html", status=403)
    update_form = TaskUpdateForm(request.POST or None, instance=task, prefix="task")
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
    stage = get_object_or_404(WorkflowStage, pk=pk)
    return render(request, "workflows/partials/stage_readiness.html", {"stage": stage, "missing": missing_documents(stage)})
