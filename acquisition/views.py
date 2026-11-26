from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from audit.models import AuditLog
from audit.services import record_event
from core.permissions import ROLE_DISTRICT_OFFICER, ROLE_NATIONAL_ADMIN, ROLE_STATE_OFFICER, ROLE_SUPER_ADMIN, has_any_role, scope_by_geography
from notifications.services import create_alert
from workflows.services import initialize_case_workflow

from .forms import AcquisitionCaseForm, ApprovalDecisionForm, ObjectionForm
from .models import AcquisitionCase, ApprovalRequest, Objection


def _cases_for(user):
    queryset = AcquisitionCase.objects.select_related("project", "parcel", "landowner", "assigned_officer").prefetch_related("workflow_stages", "objections")
    if has_any_role(user, "CITIZEN") and not has_any_role(user, ROLE_SUPER_ADMIN, ROLE_NATIONAL_ADMIN, ROLE_STATE_OFFICER, ROLE_DISTRICT_OFFICER):
        return queryset.filter(landowner__user=user)
    return scope_by_geography(user, queryset, "parcel__state", "parcel__district")


@login_required
def case_list(request):
    queryset = _cases_for(request.user).filter(is_archived=False)
    query = request.GET.get("q", "").strip()
    if query:
        queryset = queryset.filter(Q(case_id__icontains=query) | Q(project__name__icontains=query) | Q(parcel__parcel_id__icontains=query))
    if request.GET.get("status"):
        queryset = queryset.filter(status=request.GET["status"])
    page = Paginator(queryset, 15).get_page(request.GET.get("page"))
    return render(request, "crud/list.html", {"title": "Acquisition cases", "subtitle": "End-to-end governed case register", "objects": page, "create_url": "acquisition:create", "search": query, "filter_choices": AcquisitionCase.Status.choices, "active_filter": request.GET.get("status", ""), "entity_name": "case"})


@login_required
def case_detail(request, pk):
    case = get_object_or_404(_cases_for(request.user), pk=pk)
    stages = case.workflow_stages.select_related("assigned_officer", "approved_by").prefetch_related("tasks")
    details = [("Case ID", case.case_id), ("Project", f"{case.project.project_id} · {case.project.name}"), ("Parcel", case.parcel.parcel_id), ("Landowner", case.landowner.full_name), ("Current stage", case.get_current_stage_display()), ("Status", case.get_status_display()), ("Due date", case.due_date or "Not set"), ("Assigned officer", case.assigned_officer or "Unassigned")]
    sections = [("Workflow timeline", stages), ("Open objections", case.objections.exclude(status__in=[Objection.Status.CLOSED, Objection.Status.RESOLVED]).count()), ("Remarks", case.remarks or "No remarks.")]
    return render(request, "acquisition/case_detail.html", {"case": case, "title": case.case_id, "subtitle": "Acquisition case", "details": details, "sections": sections, "stages": stages, "can_manage": has_any_role(request.user, ROLE_SUPER_ADMIN, ROLE_NATIONAL_ADMIN, ROLE_STATE_OFFICER, ROLE_DISTRICT_OFFICER)})


@login_required
def case_create(request):
    if not has_any_role(request.user, ROLE_SUPER_ADMIN, ROLE_NATIONAL_ADMIN, ROLE_STATE_OFFICER, ROLE_DISTRICT_OFFICER):
        return render(request, "errors/forbidden.html", status=403)
    form = AcquisitionCaseForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        case = form.save(commit=False)
        case.created_by = request.user
        case.save()
        initialize_case_workflow(case, user=request.user)
        record_event(request=request, action=AuditLog.Action.CREATE, instance=case)
        create_alert(title=f"Case registered · {case.case_id}", category="workflow", priority="medium", project=case.project, acquisition_case=case, recipient=case.assigned_officer, description="A new acquisition case and its first workflow task are ready.")
        messages.success(request, "Acquisition case registered and first workflow stage initialized.")
        return redirect("acquisition:detail", pk=case.pk)
    return render(request, "crud/form.html", {"form": form, "title": "Register acquisition case", "subtitle": "Case ID is generated automatically", "cancel_url": "acquisition:list"})


@login_required
def objection_create(request):
    is_citizen = has_any_role(request.user, "CITIZEN") and not has_any_role(request.user, ROLE_SUPER_ADMIN, ROLE_NATIONAL_ADMIN, ROLE_STATE_OFFICER, ROLE_DISTRICT_OFFICER)
    form = ObjectionForm(request.POST or None)
    if is_citizen and hasattr(request.user, "landowner_record"):
        form.fields["landowner"].queryset = form.fields["landowner"].queryset.filter(user=request.user)
        form.fields["acquisition_case"].queryset = _cases_for(request.user)
    if request.method == "POST" and form.is_valid():
        objection = form.save()
        record_event(request=request, action=AuditLog.Action.CREATE, instance=objection)
        create_alert(title=f"Objection received · {objection.objection_id}", category="workflow", priority="high", project=objection.acquisition_case.project, acquisition_case=objection.acquisition_case, recipient=objection.assigned_officer, description="A landowner objection requires a human review.")
        messages.success(request, "Objection submitted and routed for review.")
        return redirect("acquisition:detail", pk=objection.acquisition_case.pk)
    return render(request, "crud/form.html", {"form": form, "title": "Submit objection", "subtitle": "Track a grievance with supporting documents in the vault", "cancel_url": "acquisition:list"})


@login_required
def approval_list(request):
    queryset = ApprovalRequest.objects.select_related("acquisition_case", "approver", "requested_by")
    if not has_any_role(request.user, ROLE_SUPER_ADMIN, ROLE_NATIONAL_ADMIN):
        queryset = queryset.filter(approver=request.user)
    return render(request, "acquisition/approval_list.html", {"approvals": queryset, "title": "Approvals", "subtitle": "Human authorization queue"})


@login_required
def approval_decide(request, pk):
    approval = get_object_or_404(ApprovalRequest.objects.select_related("acquisition_case__project"), pk=pk)
    if approval.approver_id and approval.approver_id != request.user.pk and not has_any_role(request.user, ROLE_SUPER_ADMIN, ROLE_NATIONAL_ADMIN):
        return render(request, "errors/forbidden.html", status=403)
    form = ApprovalDecisionForm(request.POST or None, instance=approval)
    if request.method == "POST" and form.is_valid():
        approval = form.save(commit=False)
        if approval.decision == ApprovalRequest.Decision.PENDING:
            form.add_error("decision", "Choose approved or rejected.")
        else:
            approval.decided_at = timezone.now()
            approval.approver = request.user
            approval.save()
            record_event(request=request, action=AuditLog.Action.APPROVE if approval.decision == ApprovalRequest.Decision.APPROVED else AuditLog.Action.REJECT, instance=approval, reason=approval.reason)
            messages.success(request, "Approval decision recorded in the audit trail.")
            return redirect("acquisition:approvals")
    return render(request, "crud/form.html", {"form": form, "title": approval.title, "subtitle": approval.acquisition_case.case_id, "cancel_url": "acquisition:approvals"})
