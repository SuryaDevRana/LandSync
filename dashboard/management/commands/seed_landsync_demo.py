"""Load clearly fictional records used to demonstrate the phase-one dashboard."""
from datetime import timedelta
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.utils import timezone

from notifications.models import Alert
from acquisition.models import AcquisitionCase
from compensation.models import CompensationRecord
from landowners.models import Landowner
from parcels.models import LandParcel
from projects.models import Project
from workflows.models import WorkflowTask
from workflows.services import initialize_case_workflow


DEMO_PROJECTS = [
    {
        "project_id": "DEMO-NIC-01",
        "name": "Aranya Green Corridor",
        "description": "Fictional landscape restoration and mobility corridor used for LANDSYNC demonstration.",
        "category": Project.Category.HIGHWAY,
        "state": "Northland Demo",
        "district": "Aster District",
        "status": Project.Status.IN_PROGRESS,
        "progress_percentage": 64,
        "risk_score": 31,
        "budget": Decimal("825000000.00"),
    },
    {
        "project_id": "DEMO-NIC-02",
        "name": "Suryanagar Mobility Link",
        "description": "Fictional intercity rail link used solely as seeded platform data.",
        "category": Project.Category.RAILWAY,
        "state": "Coastal Demo",
        "district": "Harbor District",
        "status": Project.Status.INITIATED,
        "progress_percentage": 38,
        "risk_score": 68,
        "budget": Decimal("1240000000.00"),
    },
    {
        "project_id": "DEMO-NIC-03",
        "name": "Nila Water Resilience Scheme",
        "description": "Fictional public water infrastructure programme for dashboard exploration.",
        "category": Project.Category.INFRASTRUCTURE,
        "state": "Riverland Demo",
        "district": "Delta District",
        "status": Project.Status.PLANNING,
        "progress_percentage": 19,
        "risk_score": 78,
        "budget": Decimal("640000000.00"),
    },
    {
        "project_id": "DEMO-NIC-04",
        "name": "Kitewind Renewable Park",
        "description": "Fictional renewable energy project for LANDSYNC interface demonstration.",
        "category": Project.Category.ENERGY,
        "state": "Windward Demo",
        "district": "Ridge District",
        "status": Project.Status.ON_HOLD,
        "progress_percentage": 47,
        "risk_score": 86,
        "budget": Decimal("975000000.00"),
    },
    {
        "project_id": "DEMO-NIC-05",
        "name": "Astra Civic Commons",
        "description": "Fictional urban public infrastructure programme used as non-official sample data.",
        "category": Project.Category.INFRASTRUCTURE,
        "state": "Central Demo",
        "district": "Civic District",
        "status": Project.Status.COMPLETED,
        "progress_percentage": 100,
        "risk_score": 12,
        "budget": Decimal("410000000.00"),
    },
]


class Command(BaseCommand):
    help = "Creates or refreshes clearly fictional demo data for the LANDSYNC phase-one dashboard."

    def handle(self, *args, **options):
        today = timezone.localdate()
        now = timezone.now()
        projects = {}

        for index, data in enumerate(DEMO_PROJECTS, start=1):
            values = {
                **data,
                "is_demo": True,
                "start_date": today - timedelta(days=150 * index),
                "target_completion_date": today + timedelta(days=80 * (6 - index)),
                "estimated_land_area": Decimal("110.00") + Decimal(index * 24),
            }
            projects[data["project_id"]], _ = Project.objects.update_or_create(
                project_id=data["project_id"], defaults=values
            )

        verification_cycle = [
            LandParcel.VerificationStatus.VERIFIED,
            LandParcel.VerificationStatus.PENDING,
            LandParcel.VerificationStatus.IN_REVIEW,
            LandParcel.VerificationStatus.VERIFIED,
            LandParcel.VerificationStatus.FAILED,
            LandParcel.VerificationStatus.VERIFIED,
        ]
        acquisition_cycle = [
            LandParcel.AcquisitionStatus.COMPLETED,
            LandParcel.AcquisitionStatus.IN_PROGRESS,
            LandParcel.AcquisitionStatus.PENDING,
            LandParcel.AcquisitionStatus.IN_PROGRESS,
            LandParcel.AcquisitionStatus.DELAYED,
            LandParcel.AcquisitionStatus.NOT_STARTED,
        ]
        coordinate_bases = [(23.11, 77.38), (19.62, 74.06), (25.18, 81.24), (28.21, 72.84), (22.64, 78.03)]
        parcels_created = 0
        for project_index, project in enumerate(projects.values(), start=1):
            base_lat, base_lng = coordinate_bases[project_index - 1]
            for parcel_number in range(1, 7):
                record_id = f"DEMO-P{project_index}-{parcel_number:03d}"
                _, created = LandParcel.objects.update_or_create(
                    parcel_id=record_id,
                    defaults={
                        "survey_number": f"D-{project_index}{parcel_number:02d}/A",
                        "project": project,
                        "state": project.state,
                        "district": project.district,
                        "village": f"Demo Village {project_index}-{parcel_number}",
                        "area": Decimal("8.40") + Decimal(parcel_number) / Decimal("10"),
                        "latitude": Decimal(str(base_lat + parcel_number * 0.035)),
                        "longitude": Decimal(str(base_lng + parcel_number * 0.042)),
                        "verification_status": verification_cycle[(project_index + parcel_number) % len(verification_cycle)],
                        "acquisition_status": acquisition_cycle[(project_index + parcel_number) % len(acquisition_cycle)],
                    },
                )
                parcels_created += int(created)

        task_definitions = [
            ("Validate ownership dossier", "verification", "in_progress", "high", 3),
            ("Review acquisition notification", "approval", "under_review", "critical", 8),
            ("Complete compensation assessment", "compensation", "not_started", "high", 13),
            ("Field survey reconciliation", "survey", "in_progress", "medium", -2),
            ("Resolve records discrepancy", "general", "blocked", "critical", -7),
        ]
        task_count = 0
        for project_index, project in enumerate(projects.values()):
            for task_index, (title, task_type, status, priority, day_offset) in enumerate(task_definitions):
                identifier = f"{project.project_id}-{task_index}"
                WorkflowTask.objects.update_or_create(
                    title=f"{identifier} · {title}",
                    project=project,
                    defaults={
                        "task_type": task_type,
                        "status": status if not (project_index == 4 and task_index == 1) else WorkflowTask.Status.COMPLETED,
                        "priority": priority,
                        "due_date": now + timedelta(days=day_offset + project_index),
                    },
                )
                task_count += 1

        owners = []
        for number in range(1, 16):
            owner, _ = Landowner.objects.update_or_create(
                landowner_id=f"DEMO-OWN-{number:03d}",
                defaults={
                    "full_name": f"Demo Landholder {number:02d}",
                    "contact_number": f"90000{number:05d}",
                    "email": f"landholder{number:02d}@example.invalid",
                    "address": f"{number} Fictional Avenue, Demo Village",
                    "state": DEMO_PROJECTS[(number - 1) % len(DEMO_PROJECTS)]["state"],
                    "district": DEMO_PROJECTS[(number - 1) % len(DEMO_PROJECTS)]["district"],
                    "village": f"Demo Village {(number - 1) % 5 + 1}",
                    "verification_status": Landowner.VerificationStatus.VERIFIED if number % 3 else Landowner.VerificationStatus.PENDING,
                    "preferred_notification_channel": Landowner.Channel.IN_APP,
                },
            )
            owners.append(owner)

        all_parcels = list(LandParcel.objects.filter(parcel_id__startswith="DEMO-").order_by("parcel_id"))
        cases = []
        for index, parcel in enumerate(all_parcels):
            owner = owners[index // 2]
            parcel.owners.add(owner)
            if index >= 18:
                continue
            case, _ = AcquisitionCase.objects.get_or_create(
                parcel=parcel,
                defaults={
                    "project": parcel.project,
                    "landowner": owner,
                    "assigned_officer": None,
                    "due_date": today + timedelta(days=14 + index),
                    "remarks": "Fictional seeded acquisition case for platform demonstration only.",
                },
            )
            if case.landowner_id != owner.pk:
                case.landowner = owner
                case.save(update_fields=("landowner", "updated_at"))
            initialize_case_workflow(case)
            cases.append(case)

        compensation_count = 0
        for index, case in enumerate(cases[:6], start=1):
            status = CompensationRecord.Status.PAID if index == 1 else (CompensationRecord.Status.APPROVED if index % 2 else CompensationRecord.Status.UNDER_REVIEW)
            record, _ = CompensationRecord.objects.update_or_create(
                acquisition_case=case,
                defaults={
                    "parcel": case.parcel,
                    "landowner": case.landowner,
                    "assessed_value": Decimal("1000000.00") + Decimal(index * 87500),
                    "compensation_amount": Decimal("1120000.00") + Decimal(index * 92500),
                    "calculation_breakdown": {"base_value": 1000000 + index * 87500, "demo_adjustment": 120000 + index * 5000},
                    "assessment_date": today - timedelta(days=10 * index),
                    "approval_status": status,
                    "payment_status": status,
                    "payment_reference": f"DEMO-PAY-{index:04d}" if status == CompensationRecord.Status.PAID else "",
                    "payment_date": today - timedelta(days=2) if status == CompensationRecord.Status.PAID else None,
                },
            )
            compensation_count += 1

        alert_definitions = [
            ("Critical workflow blockage", "workflow", "critical", "A review dependency is blocking the next acquisition action.", "DEMO-NIC-04"),
            ("Compensation assessment awaiting review", "compensation", "high", "A finance work item remains open in the demo portfolio.", "DEMO-NIC-02"),
            ("Ownership verification approaching deadline", "deadline", "medium", "A verification task reaches its demo due date shortly.", "DEMO-NIC-01"),
            ("Elevated project risk detected", "risk", "high", "Explainable risk signals require a supervisor check.", "DEMO-NIC-03"),
            ("Approval pending", "approval", "medium", "An authorized reviewer has an outstanding workflow decision.", "DEMO-NIC-05"),
        ]
        for title, category, priority, description, project_id in alert_definitions:
            Alert.objects.update_or_create(
                title=title,
                project=projects[project_id],
                defaults={"category": category, "priority": priority, "description": description, "is_read": False},
            )

        self.stdout.write(self.style.SUCCESS(
            f"LANDSYNC demo data is ready: {len(projects)} fictional projects, 30 parcels, 15 landowners, {len(cases)} cases, {compensation_count} compensation records, and workflow tasks."
        ))
        if parcels_created:
            self.stdout.write("All demo records are marked or labelled as fictional and must not be treated as official land data.")
