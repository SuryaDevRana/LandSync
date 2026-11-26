from django.test import TestCase

from .models import AuditLog
from .services import record_event
from landowners.models import Landowner
from parcels.models import LandParcel
from projects.models import Project


class AuditSerializationTests(TestCase):
    def test_many_to_many_model_values_are_json_serializable(self):
        project = Project.objects.create(
            project_id="AUDIT-PROJECT",
            name="Audit test project",
            state="Test State",
            district="Test District",
        )
        owner = Landowner.objects.create(
            landowner_id="AUDIT-OWNER",
            full_name="Audit Test Owner",
            state="Test State",
            district="Test District",
        )
        parcel = LandParcel.objects.create(
            parcel_id="AUDIT-PARCEL",
            survey_number="SURVEY-1",
            project=project,
            state="Test State",
            district="Test District",
        )
        parcel.owners.add(owner)

        event = record_event(action=AuditLog.Action.CREATE, instance=parcel)

        self.assertEqual(event.new_data["owners"], [owner.pk])
