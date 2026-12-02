"""Validated acquisition workflow transitions and task automation."""
from datetime import datetime, timedelta

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from acquisition.models import AcquisitionCase
from core.permissions import ROLE_DISTRICT_OFFICER, ROLE_NATIONAL_ADMIN, ROLE_STATE_OFFICER, ROLE_SUPER_ADMIN, has_any_role
from core.permissions import scope_by_geography
from notifications.services import create_alert

from .models import WorkflowStage, WorkflowTask


STAGE_DOCUMENTS = {
    AcquisitionCase.Stage.OWNERSHIP_VERIFICATION: ["ownership", "identity"],
    AcquisitionCase.Stage.DOCUMENT_VERIFICATION: ["ownership", "survey"],
    AcquisitionCase.Stage.NOTIFICATION: ["notice"],
    AcquisitionCase.Stage.COMPENSATION_APPROVAL: ["compensation"],
    AcquisitionCase.Stage.PAYMENT: ["approval"],
}


def initialize_case_workflow(case, user=None):
    """Create the ordered stage plan and the first actionable task for a new case."""
    if case.workflow_stages.exists():
        return
    for order, (stage_name, _) in enumerate(AcquisitionCase.Stage.choices, start=1):
        is_first = order == 1
        WorkflowStage.objects.create(
            acquisition_case=case,
            order=order,
            stage_name=stage_name,
            status=WorkflowStage.Status.IN_PROGRESS if is_first else WorkflowStage.Status.NOT_STARTED,
            assigned_officer=case.assigned_officer,
            start_date=timezone.localdate() if is_first else None,
            due_date=timezone.localdate() + timedelta(days=10 * order),
            required_document_categories=STAGE_DOCUMENTS.get(stage_name, []),
        )
    first_stage = case.workflow_stages.get(order=1)
    create_stage_task(first_stage, user=user)
    case.status = AcquisitionCase.Status.IN_PROGRESS
    case.save(update_fields=("status", "updated_at"))


def create_stage_task(stage, user=None):
    return WorkflowTask.objects.get_or_create(
        workflow_stage=stage,
        defaults={
            "title": f"{stage.acquisition_case.case_id} · {stage.get_stage_name_display()}",
            "project": stage.acquisition_case.project,
            "acquisition_case": stage.acquisition_case,
            "task_type": WorkflowTask.TaskType.GENERAL,
            "status": WorkflowTask.Status.IN_PROGRESS,
            "priority": WorkflowTask.Priority.HIGH if stage.order >= 8 else WorkflowTask.Priority.MEDIUM,
            "due_date": timezone.make_aware(datetime.combine(stage.due_date, datetime.max.time())) if stage.due_date else None,
            "assigned_to": stage.assigned_officer,
            "description": "Generated when the acquisition workflow stage became active.",
        },
    )


def missing_documents(stage):
    """Return required category codes not yet present and non-rejected for this case."""
    if not stage.required_document_categories:
        return []
    from document_vault.models import VaultDocument
    available = set(VaultDocument.objects.filter(
        acquisition_case=stage.acquisition_case,
    ).exclude(status=VaultDocument.Status.REJECTED).values_list("category", flat=True))
    return [category for category in stage.required_document_categories if category not in available]


def can_transition(stage):
    if stage.status in (WorkflowStage.Status.COMPLETED, WorkflowStage.Status.REJECTED):
        return False, "This workflow stage has already been decided."
    previous = stage.acquisition_case.workflow_stages.filter(order__lt=stage.order).order_by("-order").first()
    if previous and previous.status != WorkflowStage.Status.COMPLETED:
        return False, "Complete the preceding workflow stage first."
    missing = missing_documents(stage)
    if missing:
        return False, f"Required documents are missing: {', '.join(missing)}."
    open_tasks = stage.tasks.exclude(status=WorkflowTask.Status.COMPLETED)
    if open_tasks.exists():
        return False, "Complete the stage's assigned tasks before approval."
    return True, ""


def complete_stage(stage, user, comments=""):
    """Perform a human-authorized stage completion and unlock the next stage."""
    if not has_any_role(user, ROLE_SUPER_ADMIN, ROLE_NATIONAL_ADMIN, ROLE_STATE_OFFICER, ROLE_DISTRICT_OFFICER):
        raise ValidationError("Only authorized acquisition officers may approve a workflow stage.")
    if not scope_by_geography(
        user,
        AcquisitionCase.objects.filter(pk=stage.acquisition_case_id),
        state_field="parcel__state",
        district_field="parcel__district",
    ).exists():
        raise ValidationError("This workflow stage is outside your geographic assignment.")
    if stage.assigned_officer_id and stage.assigned_officer_id != user.pk and not has_any_role(user, ROLE_SUPER_ADMIN, ROLE_NATIONAL_ADMIN):
        raise ValidationError("This workflow stage is assigned to another officer.")
    allowed, reason = can_transition(stage)
    if not allowed:
        stage.status = WorkflowStage.Status.BLOCKED
        stage.comments = reason
        stage.save(update_fields=("status", "comments", "updated_at"))
        create_alert(
            title=f"Workflow blocked · {stage.acquisition_case.case_id}",
            category="workflow",
            priority="high",
            project=stage.acquisition_case.project,
            acquisition_case=stage.acquisition_case,
            recipient=stage.assigned_officer,
            description=reason,
            dedupe_key="workflow-blocked",
        )
        raise ValidationError(reason)
    with transaction.atomic():
        stage.status = WorkflowStage.Status.COMPLETED
        stage.approved_by = user
        stage.completion_date = timezone.localdate()
        stage.comments = comments or stage.comments
        stage.save(update_fields=("status", "approved_by", "completion_date", "comments", "updated_at"))
        stage.tasks.exclude(status=WorkflowTask.Status.COMPLETED).update(status=WorkflowTask.Status.COMPLETED, completed_at=timezone.now())

        case = stage.acquisition_case
        next_stage = case.workflow_stages.filter(order__gt=stage.order).order_by("order").first()
        if next_stage:
            next_stage.status = WorkflowStage.Status.IN_PROGRESS
            next_stage.start_date = timezone.localdate()
            next_stage.save(update_fields=("status", "start_date", "updated_at"))
            create_stage_task(next_stage, user=user)
            case.current_stage = next_stage.stage_name
            case.status = AcquisitionCase.Status.IN_PROGRESS
            create_alert(
                title=f"New workflow action · {case.case_id}",
                category="workflow",
                priority="medium",
                project=case.project,
                acquisition_case=case,
                recipient=next_stage.assigned_officer,
                description=f"{next_stage.get_stage_name_display()} is ready for human action.",
                dedupe_key=f"stage-{next_stage.pk}",
            )
        else:
            case.current_stage = AcquisitionCase.Stage.CLOSURE
            case.status = AcquisitionCase.Status.COMPLETED
        case.save(update_fields=("current_stage", "status", "updated_at"))
        return next_stage


def process_deadlines(today=None):
    """Scheduled reminder, overdue, and escalation routine. Safe to run repeatedly."""
    today = today or timezone.localdate()
    now = timezone.now()
    active = WorkflowTask.objects.exclude(status=WorkflowTask.Status.COMPLETED).select_related("project", "acquisition_case", "assigned_to")
    counters = {"reminders": 0, "overdue": 0, "escalations": 0}
    for task in active.exclude(due_date__isnull=True):
        due_date = timezone.localtime(task.due_date).date()
        days_remaining = (due_date - today).days
        if days_remaining in {1, 3, 7}:
            _, created = create_alert(
                title=f"Deadline in {days_remaining} day{'s' if days_remaining != 1 else ''} · {task.title}",
                category="deadline",
                priority="high" if days_remaining <= 3 else "medium",
                project=task.project,
                acquisition_case=task.acquisition_case,
                task=task,
                recipient=task.assigned_to,
                description="Complete or request review before the scheduled due date.",
                dedupe_key=f"reminder-{days_remaining}-{task.pk}",
            )
            counters["reminders"] += int(created)
        elif days_remaining < 0:
            if task.status != WorkflowTask.Status.BLOCKED:
                task.status = WorkflowTask.Status.BLOCKED
                task.priority = WorkflowTask.Priority.CRITICAL
                task.save(update_fields=("status", "priority", "updated_at"))
                counters["overdue"] += 1
            _, escalated = create_alert(
                title=f"Overdue workflow task · {task.title}",
                category="overdue",
                priority="critical",
                project=task.project,
                acquisition_case=task.acquisition_case,
                task=task,
                recipient=task.assigned_to,
                description="This work item exceeded its deadline and requires supervisor attention.",
                dedupe_key=f"overdue-{task.pk}",
            )
            counters["escalations"] += int(escalated)
    return counters
