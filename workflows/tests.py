from datetime import timedelta

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.utils import timezone

from acquisition.models import AcquisitionCase
from landowners.models import Landowner
from parcels.models import LandParcel
from projects.models import Project

from .models import WorkflowStage
from .services import complete_stage, initialize_case_workflow


class WorkflowServiceTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(username="district", password="secure-test-pass-123")
        group, _ = Group.objects.get_or_create(name="DISTRICT_OFFICER")
        self.user.groups.add(group)
        self.user.landsync_profile.assigned_district = "Test District"
        self.user.landsync_profile.save()
        self.project = Project.objects.create(project_id="P-001", name="Test Project", state="Test State", district="Test District")
        self.owner = Landowner.objects.create(landowner_id="OWN-001", full_name="Test Owner", state="Test State", district="Test District")
        self.parcel = LandParcel.objects.create(parcel_id="PAR-001", survey_number="1/A", project=self.project, state="Test State", district="Test District")
        self.parcel.owners.add(self.owner)
        self.case = AcquisitionCase.objects.create(project=self.project, parcel=self.parcel, landowner=self.owner, assigned_officer=self.user)
        initialize_case_workflow(self.case, user=self.user)

    def _complete_open_task(self, stage):
        for task in stage.tasks.all():
            task.complete()

    def test_transition_blocks_when_required_documents_are_missing(self):
        stages = list(self.case.workflow_stages.order_by("order"))
        for stage in stages[:3]:
            self._complete_open_task(stage)
            complete_stage(stage, self.user)
        ownership = WorkflowStage.objects.get(acquisition_case=self.case, order=4)
        self._complete_open_task(ownership)
        with self.assertRaisesMessage(ValidationError, "Required documents are missing"):
            complete_stage(ownership, self.user)
        ownership.refresh_from_db()
        self.assertEqual(ownership.status, WorkflowStage.Status.BLOCKED)
