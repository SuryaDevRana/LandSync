from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render

from audit.models import AuditLog
from audit.services import record_event
from core.permissions import ROLE_DISTRICT_OFFICER, ROLE_NATIONAL_ADMIN, ROLE_STATE_OFFICER, ROLE_SUPER_ADMIN, ROLE_VERIFICATION_OFFICER, has_any_role, scope_by_geography

from .forms import LandownerForm
from .models import Landowner


def _owners_for(user):
    if has_any_role(user, "CITIZEN") and not has_any_role(user, ROLE_SUPER_ADMIN, ROLE_NATIONAL_ADMIN, ROLE_STATE_OFFICER, ROLE_DISTRICT_OFFICER):
        return Landowner.objects.filter(user=user)
    return scope_by_geography(user, Landowner.objects.select_related("user"), "state", "district")


@login_required
def landowner_list(request):
    queryset = _owners_for(request.user).filter(is_archived=False)
    if request.GET.get("q"):
        query = request.GET["q"].strip()
        queryset = queryset.filter(Q(landowner_id__icontains=query) | Q(full_name__icontains=query) | Q(district__icontains=query))
    if request.GET.get("verification_status"):
        queryset = queryset.filter(verification_status=request.GET["verification_status"])
    page = Paginator(queryset, 12).get_page(request.GET.get("page"))
    return render(request, "crud/list.html", {"title": "Landowners", "subtitle": "Protected personal records", "objects": page, "create_url": "landowners:create", "search": request.GET.get("q", ""), "filter_choices": Landowner.VerificationStatus.choices, "active_filter": request.GET.get("verification_status", ""), "entity_name": "landowner"})


@login_required
def landowner_detail(request, pk):
    owner = get_object_or_404(_owners_for(request.user), pk=pk)
    details = [("Landowner ID", owner.landowner_id), ("Verification", owner.get_verification_status_display()), ("Location", f"{owner.village}, {owner.district}, {owner.state}"), ("Notification", owner.get_preferred_notification_channel_display()), ("Contact", owner.contact_number or "Restricted / not recorded"), ("Email", owner.email or "Restricted / not recorded")]
    sections = [("Address", owner.address or "Not recorded."), ("Linked parcels", ", ".join(owner.parcels.values_list("parcel_id", flat=True)) or "No linked parcels."), ("Acquisition history", ", ".join(owner.acquisition_cases.values_list("case_id", flat=True)) or "No acquisition cases.")]
    return render(request, "crud/detail.html", {"object": owner, "title": owner.full_name, "subtitle": owner.landowner_id, "details": details, "sections": sections, "edit_url": "landowners:edit" if not has_any_role(request.user, "CITIZEN") else None})


@login_required
def landowner_create(request):
    if not has_any_role(request.user, ROLE_SUPER_ADMIN, ROLE_NATIONAL_ADMIN, ROLE_STATE_OFFICER, ROLE_DISTRICT_OFFICER, ROLE_VERIFICATION_OFFICER):
        return render(request, "errors/forbidden.html", status=403)
    form = LandownerForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        owner = form.save()
        record_event(request=request, action=AuditLog.Action.CREATE, instance=owner)
        messages.success(request, "Landowner record created.")
        return redirect("landowners:detail", pk=owner.pk)
    return render(request, "crud/form.html", {"form": form, "title": "Register landowner", "subtitle": "Protected personal information", "cancel_url": "landowners:list"})


@login_required
def landowner_edit(request, pk):
    owner = get_object_or_404(_owners_for(request.user), pk=pk)
    if not has_any_role(request.user, ROLE_SUPER_ADMIN, ROLE_NATIONAL_ADMIN, ROLE_STATE_OFFICER, ROLE_DISTRICT_OFFICER, ROLE_VERIFICATION_OFFICER):
        return render(request, "errors/forbidden.html", status=403)
    form = LandownerForm(request.POST or None, instance=owner)
    if request.method == "POST" and form.is_valid():
        owner = form.save()
        record_event(request=request, action=AuditLog.Action.UPDATE, instance=owner)
        messages.success(request, "Landowner record updated.")
        return redirect("landowners:detail", pk=owner.pk)
    return render(request, "crud/form.html", {"form": form, "title": f"Edit {owner.landowner_id}", "subtitle": owner.full_name, "cancel_url": "landowners:detail", "cancel_args": [owner.pk]})
