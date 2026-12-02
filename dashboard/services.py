"""Read-only aggregation services for the LANDSYNC command dashboard."""
from __future__ import annotations

from datetime import date

from django.db.models import Avg, Count
from django.db.models import Sum
from django.db.models.functions import TruncMonth
from django.utils import timezone

from core.permissions import scope_by_geography

from notifications.models import Alert
from parcels.models import LandParcel
from projects.models import Project
from workflows.models import WorkflowTask


def _last_six_months(today: date) -> list[date]:
    """Return first-of-month dates, oldest first, without a dateutil dependency."""
    months = []
    year, month = today.year, today.month
    for _ in range(6):
        months.append(date(year, month, 1))
        month -= 1
        if month == 0:
            year, month = year - 1, 12
    return list(reversed(months))


def get_dashboard_context(user=None) -> dict:
    """Build efficient, database-derived data for the executive dashboard."""
    now = timezone.now()
    projects = Project.objects.all()
    if user:
        projects = scope_by_geography(user, projects, "state", "district")
    parcels = LandParcel.objects.filter(project__in=projects)
    tasks = WorkflowTask.objects.filter(project__in=projects)
    active_project_statuses = [Project.Status.INITIATED, Project.Status.IN_PROGRESS]
    incomplete_task_statuses = [
        WorkflowTask.Status.NOT_STARTED,
        WorkflowTask.Status.IN_PROGRESS,
        WorkflowTask.Status.UNDER_REVIEW,
        WorkflowTask.Status.BLOCKED,
    ]

    active_acquisitions = projects.filter(status__in=active_project_statuses).count()
    total_parcels = parcels.count()
    verified_parcels = parcels.filter(verification_status=LandParcel.VerificationStatus.VERIFIED).count()
    pending_approvals = tasks.filter(status=WorkflowTask.Status.UNDER_REVIEW).count()
    compensation_pending = tasks.filter(
        task_type=WorkflowTask.TaskType.COMPENSATION,
        status__in=incomplete_task_statuses,
    ).count()
    overdue_cases = tasks.filter(due_date__lt=now, status__in=incomplete_task_statuses).count()
    average_progress = projects.aggregate(value=Avg("progress_percentage"))["value"] or 0
    total_area = parcels.aggregate(value=Sum("area"))["value"] or 0
    verification_rate = round((verified_parcels / total_parcels) * 100) if total_parcels else 0
    overdue_rate = round((overdue_cases / tasks.exclude(status=WorkflowTask.Status.COMPLETED).count()) * 100) if tasks.exclude(status=WorkflowTask.Status.COMPLETED).count() else 0
    portfolio_health = 100 - min(100, (overdue_cases * 5) + (projects.filter(risk_score__gte=50).count() * 3))

    metrics = [
        {"label": "Total projects", "value": projects.count(), "detail": "Portfolio inventory", "icon": "layers", "tone": "blue"},
        {"label": "Active acquisitions", "value": active_acquisitions, "detail": "Initiated or in progress", "icon": "activity", "tone": "teal"},
        {"label": "Land parcels", "value": total_parcels, "detail": "Registered in platform", "icon": "map", "tone": "violet"},
        {"label": "Verified parcels", "value": verified_parcels, "detail": "Ownership checks complete", "icon": "shield-check", "tone": "green"},
        {"label": "Pending approvals", "value": pending_approvals, "detail": "Awaiting authorized review", "icon": "stamp", "tone": "amber"},
        {"label": "Compensation pending", "value": compensation_pending, "detail": "Open finance work items", "icon": "wallet", "tone": "rose"},
        {"label": "Overdue cases", "value": overdue_cases, "detail": "Open work past due date", "icon": "clock-alert", "tone": "rose"},
        {"label": "Acquisition progress", "value": round(float(average_progress)), "suffix": "%", "detail": "Average project completion", "icon": "trending-up", "tone": "teal"},
    ]

    project_statuses = list(projects.values("status").annotate(total=Count("id")))
    status_lookup = {item["status"]: item["total"] for item in project_statuses}
    status_labels = ["Planning", "Initiated", "In progress", "On hold", "Completed"]
    status_values = [
        status_lookup.get(Project.Status.PLANNING, 0),
        status_lookup.get(Project.Status.INITIATED, 0),
        status_lookup.get(Project.Status.IN_PROGRESS, 0),
        status_lookup.get(Project.Status.ON_HOLD, 0),
        status_lookup.get(Project.Status.COMPLETED, 0),
    ]

    months = _last_six_months(now.date())
    monthly_counts = {
        item["month"].date(): item["total"]
        for item in projects.filter(created_at__date__gte=months[0])
        .annotate(month=TruncMonth("created_at"))
        .values("month")
        .annotate(total=Count("id"))
    }
    acquisition_trend = {
        "labels": [month.strftime("%b") for month in months],
        "values": [monthly_counts.get(month, 0) for month in months],
    }

    map_points = [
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
            "demo": True,
            "lat": float(parcel.latitude),
            "lng": float(parcel.longitude),
        }
        for parcel in parcels.filter(
            project__is_demo=True, latitude__isnull=False, longitude__isnull=False
        ).select_related("project")[:80]
    ]

    alerts = Alert.objects.select_related("project").filter(project__in=projects)[:5]
    unread_alerts = Alert.objects.filter(project__in=projects, is_read=False).count()
    upcoming_tasks = list(
        tasks.filter(due_date__gte=now, status__in=incomplete_task_statuses)
        .select_related("project", "assigned_to")
        .order_by("due_date")[:5]
    )
    recently_updated = list(
        tasks.select_related("project", "assigned_to").order_by("-updated_at")[:5]
    )

    return {
        "metrics": metrics,
        "alerts": alerts,
        "unread_alerts": unread_alerts,
        "upcoming_tasks": upcoming_tasks,
        "recently_updated": recently_updated,
        "critical_projects": projects.filter(risk_score__gte=75).count(),
        "high_risk_projects": projects.filter(risk_score__gte=50, risk_score__lt=75).count(),
        "project_count": projects.count(),
        "total_area": round(float(total_area), 1),
        "verification_rate": verification_rate,
        "overdue_rate": overdue_rate,
        "portfolio_health": max(0, portfolio_health),
        "acquisition_trend": acquisition_trend,
        "status_chart": {"labels": status_labels, "values": status_values},
        "map_points": map_points,
    }

