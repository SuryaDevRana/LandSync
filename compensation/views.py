from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from datetime import timedelta

from audit.models import AuditLog
from audit.services import record_event
from core.permissions import ROLE_AUDITOR, ROLE_DISTRICT_OFFICER, ROLE_FINANCE_OFFICER, ROLE_NATIONAL_ADMIN, ROLE_STATE_OFFICER, ROLE_SUPER_ADMIN, ROLE_VERIFICATION_OFFICER, has_any_role, scope_by_geography
from notifications.services import create_alert
from workflows.models import WorkflowTask

from .forms import CompensationForm
from .models import CompensationRecord


def _compensations_for(user):
    queryset = CompensationRecord.objects.select_related("acquisition_case", "parcel", "landowner", "finance_officer", "acquisition_case__project")
    if has_any_role(user, "CITIZEN") and not has_any_role(
        user,
        ROLE_SUPER_ADMIN,
        ROLE_NATIONAL_ADMIN,
        ROLE_STATE_OFFICER,
        ROLE_DISTRICT_OFFICER,
        ROLE_VERIFICATION_OFFICER,
        ROLE_FINANCE_OFFICER,
        ROLE_AUDITOR,
    ):
        return queryset.filter(landowner__user=user)
    return scope_by_geography(user, queryset, "parcel__state", "parcel__district")


@login_required
def compensation_list(request):
    page = Paginator(_compensations_for(request.user), 15).get_page(request.GET.get("page"))
    return render(request, "crud/list.html", {"title": "Compensation", "subtitle": "Sensitive assessment and payment records", "objects": page, "create_url": "compensation:create" if has_any_role(request.user, ROLE_SUPER_ADMIN, ROLE_NATIONAL_ADMIN, ROLE_FINANCE_OFFICER) else None, "entity_name": "compensation"})


@login_required
def compensation_detail(request, pk):
    record = get_object_or_404(_compensations_for(request.user), pk=pk)
    details = [("Compensation ID", record.compensation_id), ("Case", record.acquisition_case.case_id), ("Parcel", record.parcel.parcel_id), ("Landowner", record.landowner.full_name), ("Assessed value", f"₹{record.assessed_value:,.2f}"), ("Award", f"₹{record.compensation_amount:,.2f}"), ("Approval", record.get_approval_status_display()), ("Payment", record.get_payment_status_display()), ("Reference", record.payment_reference or "Not recorded")]
    return render(request, "crud/detail.html", {"object": record, "title": record.compensation_id, "subtitle": "Compensation record", "details": details, "sections": [("Calculation breakdown", record.calculation_breakdown or "Not recorded."), ("Remarks", record.remarks or "No remarks.")], "edit_url": "compensation:edit" if has_any_role(request.user, ROLE_SUPER_ADMIN, ROLE_NATIONAL_ADMIN, ROLE_FINANCE_OFFICER) else None})


@login_required
def compensation_create(request):
    if not has_any_role(request.user, ROLE_SUPER_ADMIN, ROLE_NATIONAL_ADMIN, ROLE_FINANCE_OFFICER):
        return render(request, "errors/forbidden.html", status=403)
    form = CompensationForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        record = form.save()
        record_event(request=request, action=AuditLog.Action.CREATE, instance=record)
        messages.success(request, "Compensation assessment created.")
        return redirect("compensation:detail", pk=record.pk)
    return render(request, "crud/form.html", {"form": form, "title": "Create compensation assessment", "subtitle": "Restricted finance operation", "cancel_url": "compensation:list"})


@login_required
def compensation_edit(request, pk):
    record = get_object_or_404(_compensations_for(request.user), pk=pk)
    if not has_any_role(request.user, ROLE_SUPER_ADMIN, ROLE_NATIONAL_ADMIN, ROLE_FINANCE_OFFICER):
        return render(request, "errors/forbidden.html", status=403)
    old_approval, old_payment = record.approval_status, record.payment_status
    form = CompensationForm(request.POST or None, instance=record)
    if request.method == "POST" and form.is_valid():
        record = form.save()
        record_event(request=request, action=AuditLog.Action.UPDATE, instance=record, previous_data={"approval_status": old_approval, "payment_status": old_payment})
        if old_approval != CompensationRecord.Status.APPROVED and record.approval_status == CompensationRecord.Status.APPROVED:
            task = WorkflowTask.objects.create(title=f"Finance payment processing · {record.compensation_id}", project=record.acquisition_case.project, acquisition_case=record.acquisition_case, task_type=WorkflowTask.TaskType.COMPENSATION, status=WorkflowTask.Status.NOT_STARTED, priority=WorkflowTask.Priority.HIGH, assigned_to=record.finance_officer, due_date=timezone.now() + timedelta(days=7))
            create_alert(title=f"Compensation approved · {record.compensation_id}", category="compensation", priority="high", project=record.acquisition_case.project, acquisition_case=record.acquisition_case, task=task, recipient=record.finance_officer, description="A finance payment task has been created for an approved compensation record.")
        if old_payment != CompensationRecord.Status.PAID and record.payment_status == CompensationRecord.Status.PAID:
            create_alert(title=f"Payment recorded · {record.compensation_id}", category="compensation", priority="medium", project=record.acquisition_case.project, acquisition_case=record.acquisition_case, description="Payment status has been recorded by an authorized finance officer.")
        messages.success(request, "Compensation record updated.")
        return redirect("compensation:detail", pk=record.pk)
    return render(request, "crud/form.html", {"form": form, "title": f"Edit {record.compensation_id}", "subtitle": "Restricted finance operation", "cancel_url": "compensation:detail", "cancel_args": [record.pk]})
