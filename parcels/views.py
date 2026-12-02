from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_POST

from audit.models import AuditLog
from audit.services import record_event
from core.permissions import ROLE_DISTRICT_OFFICER, ROLE_NATIONAL_ADMIN, ROLE_STATE_OFFICER, ROLE_SUPER_ADMIN, ROLE_VERIFICATION_OFFICER, has_any_role, scope_by_geography

from .forms import LandParcelForm
from .models import LandParcel


def _parcels_for(user):
    queryset = LandParcel.objects.select_related("project", "assigned_officer").prefetch_related("owners")
    if has_any_role(user, "CITIZEN") and not has_any_role(user, ROLE_SUPER_ADMIN, ROLE_NATIONAL_ADMIN, ROLE_STATE_OFFICER, ROLE_DISTRICT_OFFICER):
        return queryset.filter(owners__user=user).distinct()
    return scope_by_geography(user, queryset, "state", "district")


def _geopulse_points(request):
    parcels = _parcels_for(request.user).filter(
        is_archived=False,
        latitude__isnull=False,
        longitude__isnull=False,
    )
    if request.GET.get("project"):
        parcels = parcels.filter(project_id=request.GET["project"])
    if request.GET.get("status"):
        parcels = parcels.filter(acquisition_status=request.GET["status"])
    return [
        {
            "id": parcel.parcel_id,
            "survey": parcel.survey_number,
            "village": parcel.village or "Village not recorded",
            "district": parcel.district,
            "project": parcel.project.name,
            "project_id": parcel.project.project_id,
            "status": parcel.acquisition_status,
            "verification": parcel.get_verification_status_display(),
            "area": float(parcel.area),
            "area_unit": parcel.area_unit,
            "lat": float(parcel.latitude),
            "lng": float(parcel.longitude),
            "demo": parcel.project.is_demo,
        }
        for parcel in parcels.select_related("project").order_by("-updated_at", "-pk")[:250]
    ]


@login_required
def parcel_list(request):
    queryset = _parcels_for(request.user).filter(is_archived=False)
    query = request.GET.get("q", "").strip()
    if query:
        queryset = queryset.filter(Q(parcel_id__icontains=query) | Q(survey_number__icontains=query) | Q(village__icontains=query))
    for field in ("verification_status", "acquisition_status", "state", "district", "project_id"):
        if request.GET.get(field):
            queryset = queryset.filter(**{field: request.GET[field]})
    page = Paginator(queryset, 15).get_page(request.GET.get("page"))
    return render(request, "crud/list.html", {"title": "Land parcels", "subtitle": "Survey, ownership, and acquisition intelligence", "objects": page, "create_url": "parcels:create", "search": query, "filter_choices": LandParcel.AcquisitionStatus.choices, "active_filter": request.GET.get("acquisition_status", ""), "entity_name": "parcel"})


@login_required
def geopulse_map(request):
    points = _geopulse_points(request)
    return render(request, "parcels/geopulse_map.html", {"points": points, "projects": _parcels_for(request.user).values("project_id", "project__name").distinct(), "statuses": LandParcel.AcquisitionStatus.choices})


@never_cache
@require_GET
@login_required
def geopulse_data(request):
    return JsonResponse({"points": _geopulse_points(request)})


@login_required
def parcel_detail(request, pk):
    parcel = get_object_or_404(_parcels_for(request.user), pk=pk)
    details = [("Parcel ID", parcel.parcel_id), ("Survey number", parcel.survey_number), ("Project", parcel.project.project_id), ("Location", f"{parcel.village}, {parcel.district}, {parcel.state}"), ("Area", f"{parcel.area} {parcel.area_unit}"), ("Verification", parcel.get_verification_status_display()), ("Acquisition", parcel.get_acquisition_status_display()), ("Compensation", parcel.get_compensation_status_display()), ("Risk", parcel.risk_level.title())]
    owner_names = ", ".join(parcel.owners.values_list("full_name", flat=True)) or "No landowner linked"
    case_id = getattr(getattr(parcel, "acquisition_case", None), "case_id", "No acquisition case")
    sections = [("Landowners", owner_names), ("Acquisition case", case_id), ("Remarks", parcel.remarks or "No remarks."), ("Map location", f"{parcel.latitude or '—'}, {parcel.longitude or '—'}")]
    return render(request, "crud/detail.html", {"object": parcel, "title": parcel.parcel_id, "subtitle": parcel.survey_number, "details": details, "sections": sections, "edit_url": "parcels:edit" if not has_any_role(request.user, "CITIZEN") else None})


@login_required
def parcel_create(request):
    if not has_any_role(request.user, ROLE_SUPER_ADMIN, ROLE_NATIONAL_ADMIN, ROLE_STATE_OFFICER, ROLE_DISTRICT_OFFICER, ROLE_VERIFICATION_OFFICER):
        return render(request, "errors/forbidden.html", status=403)
    form = LandParcelForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        parcel = form.save()
        record_event(request=request, action=AuditLog.Action.CREATE, instance=parcel)
        messages.success(request, "Land parcel registered.")
        return redirect("parcels:detail", pk=parcel.pk)
    return render(request, "crud/form.html", {"form": form, "title": "Register parcel", "subtitle": "Add a governed land record", "cancel_url": "parcels:list", "map_picker": True})


@login_required
def parcel_edit(request, pk):
    parcel = get_object_or_404(_parcels_for(request.user), pk=pk, is_archived=False)
    if not has_any_role(request.user, ROLE_SUPER_ADMIN, ROLE_NATIONAL_ADMIN, ROLE_STATE_OFFICER, ROLE_DISTRICT_OFFICER, ROLE_VERIFICATION_OFFICER):
        return render(request, "errors/forbidden.html", status=403)
    form = LandParcelForm(request.POST or None, instance=parcel)
    if request.method == "POST" and form.is_valid():
        parcel = form.save()
        record_event(request=request, action=AuditLog.Action.UPDATE, instance=parcel)
        messages.success(request, "Parcel updated.")
        return redirect("parcels:detail", pk=parcel.pk)
    return render(request, "crud/form.html", {"form": form, "title": f"Edit {parcel.parcel_id}", "subtitle": parcel.survey_number, "cancel_url": "parcels:detail", "cancel_args": [parcel.pk], "map_picker": True})


@require_POST
@login_required
def parcel_archive(request, pk):
    parcel = get_object_or_404(_parcels_for(request.user), pk=pk)
    if not has_any_role(request.user, ROLE_SUPER_ADMIN, ROLE_NATIONAL_ADMIN):
        return render(request, "errors/forbidden.html", status=403)
    parcel.is_archived = True
    parcel.save(update_fields=("is_archived", "updated_at"))
    record_event(request=request, action=AuditLog.Action.ARCHIVE, instance=parcel)
    messages.success(request, "Parcel archived. It remains retained in the audit trail.")
    return redirect("parcels:list")
