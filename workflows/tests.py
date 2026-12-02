from datetime import timedelta

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.utils import timezone
from django.urls import reverse

from acquisition.models import AcquisitionCase
from landowners.models import Landowner
from parcels.models import LandParcel
from projects.models import Project

from .models import WorkflowStage
from .forms import TaskUpdateForm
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

    def test_out_of_geography_officer_cannot_read_or_complete_case_workflow(self):
        outsider = get_user_model().objects.create_user(
            username="other-district",
            password="secure-test-pass-123",
        )
        group = Group.objects.get(name="DISTRICT_OFFICER")
        outsider.groups.add(group)
        outsider.landsync_profile.assigned_district = "Other District"
        outsider.landsync_profile.save()
        stage = self.case.workflow_stages.first()
        task = stage.tasks.first()
        client = self.client
        client.force_login(outsider)

        self.assertEqual(client.get(reverse("workflows:task_detail", args=[task.pk])).status_code, 403)
        self.assertEqual(client.get(reverse("workflows:stage_readiness", args=[stage.pk])).status_code, 403)
        self.assertEqual(
            client.post(reverse("workflows:stage_complete", args=[stage.pk])).status_code,
            403,
        )
        stage.refresh_from_db()
        self.assertEqual(stage.status, WorkflowStage.Status.IN_PROGRESS)

    def test_officer_cannot_complete_stage_assigned_to_another_officer(self):
        other_officer = get_user_model().objects.create_user(
            username="assigned-officer",
            password="secure-test-pass-123",
        )
        other_officer.groups.add(Group.objects.get(name="DISTRICT_OFFICER"))
        other_officer.landsync_profile.assigned_district = "Test District"
        other_officer.landsync_profile.save()
        stage = self.case.workflow_stages.first()
        stage.assigned_officer = other_officer
        stage.save(update_fields=("assigned_officer",))

        with self.assertRaisesMessage(ValidationError, "assigned to another officer"):
            complete_stage(stage, self.user)

    def test_task_assignment_choices_stay_within_officers_geography(self):
        outside_officer = get_user_model().objects.create_user(
            username="outside-assignee",
            password="secure-test-pass-123",
        )
        outside_officer.groups.add(Group.objects.get(name="DISTRICT_OFFICER"))
        outside_officer.landsync_profile.assigned_district = "Other District"
        outside_officer.landsync_profile.save()
        task = self.case.workflow_stages.first().tasks.first()

        form = TaskUpdateForm(instance=task, user=self.user)

        self.assertIn(self.user, form.fields["assigned_to"].queryset)
        self.assertNotIn(outside_officer, form.fields["assigned_to"].queryset)
