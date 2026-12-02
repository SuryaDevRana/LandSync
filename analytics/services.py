"""Explainable, database-driven decision support. No legal decisions are automated."""
from datetime import timedelta

from django.db.models import Count
from django.utils import timezone

from acquisition.models import AcquisitionCase, Objection
from compensation.models import CompensationRecord
from core.permissions import scope_by_geography
from document_vault.models import VaultDocument
from parcels.models import LandParcel
from projects.models import Project
from workflows.models import WorkflowStage, WorkflowTask


def risk_for_case(case):
    now = timezone.now()
    score, factors = 0, []
    overdue = case.tasks.exclude(status=WorkflowTask.Status.COMPLETED).filter(due_date__lt=now).count()
    if overdue:
        points = min(30, overdue * 10)
        score += points
        factors.append((points, f"{overdue} overdue task{'s' if overdue != 1 else ''}"))
    if case.parcel.verification_status != LandParcel.VerificationStatus.VERIFIED:
        score += 15
        factors.append((15, "ownership verification remains incomplete"))
    unresolved = case.objections.exclude(status__in=[Objection.Status.RESOLVED, Objection.Status.CLOSED, Objection.Status.REJECTED]).count()
    if unresolved:
        points = min(20, unresolved * 10)
        score += points
        factors.append((points, f"{unresolved} unresolved objection{'s' if unresolved != 1 else ''}"))
    documents = VaultDocument.objects.filter(acquisition_case=case).exclude(status=VaultDocument.Status.REJECTED).count()
    if not documents:
        score += 15
        factors.append((15, "no verified supporting document is linked"))
    compensation = getattr(case, "compensation", None)
    if compensation and compensation.payment_status not in (CompensationRecord.Status.PAID, CompensationRecord.Status.ASSESSMENT_PENDING):
        score += 10
        factors.append((10, "compensation has not completed payment"))
    latest_stage = case.workflow_stages.order_by("-updated_at").first()
    if latest_stage and latest_stage.updated_at < now - timedelta(days=14):
        score += 10
        factors.append((10, "workflow stage has not moved for more than 14 days"))
    return min(100, score), factors


def risk_category(score):
    return "Critical" if score >= 75 else "High" if score >= 50 else "Moderate" if score >= 30 else "Low"


def decision_support_data(user=None):
    projects = Project.objects.all()
    if user is not None:
        projects = scope_by_geography(user, projects, "state", "district")
    cases = AcquisitionCase.objects.filter(project__in=projects).select_related(
        "project", "parcel", "landowner"
    ).prefetch_related("tasks", "objections", "workflow_stages")
    tasks = WorkflowTask.objects.filter(project__in=projects)
    stages = WorkflowStage.objects.filter(acquisition_case__in=cases)
    compensations = CompensationRecord.objects.filter(acquisition_case__in=cases)
    risks = []
    for case in cases:
        score, factors = risk_for_case(case)
        risks.append({"case": case, "score": score, "category": risk_category(score), "factors": factors})
    risks.sort(key=lambda record: record["score"], reverse=True)
    bottlenecks = list(stages.exclude(status__in=[WorkflowStage.Status.COMPLETED, WorkflowStage.Status.REJECTED]).values("stage_name").annotate(total=Count("id")).order_by("-total")[:5])
    recommendations = []
    if bottlenecks:
        top = bottlenecks[0]
        label = dict(AcquisitionCase.Stage.choices).get(top["stage_name"], top["stage_name"])
        recommendations.append({"title": f"Prioritize {label.lower()}", "reason": f"{top['total']} open cases are concentrated in this workflow stage.", "action": "Review officer capacity and pending evidence."})
    high_risk = [item for item in risks if item["score"] >= 50]
    if high_risk:
        recommendations.append({"title": "Escalate high-risk cases", "reason": f"{len(high_risk)} case(s) score 50 or more through explainable rules.", "action": "Review overdue tasks, objections, and missing documents."})
    pending_comp = compensations.exclude(payment_status=CompensationRecord.Status.PAID).count()
    if pending_comp:
        recommendations.append({"title": "Review pending compensation", "reason": f"{pending_comp} compensation record(s) are not yet paid.", "action": "Confirm assessment, approval, and payment dependencies."})
    return {"risks": risks[:12], "bottlenecks": bottlenecks, "recommendations": recommendations, "portfolio": {"projects": projects.count(), "cases": cases.count(), "pending_compensation": pending_comp, "overdue_tasks": tasks.exclude(status=WorkflowTask.Status.COMPLETED).filter(due_date__lt=timezone.now()).count()}}
