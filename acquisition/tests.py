from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import TestCase
from django.urls import reverse

from core.permissions import ROLE_STATE_OFFICER
from landowners.models import Landowner
from notifications.models import Alert
from parcels.models import LandParcel
from projects.models import Project

from .models import AcquisitionCase, ApprovalRequest, Objection


class ApprovalWorkflowTests(TestCase):
    def setUp(self):
        user_model = get_user_model()
        group, _ = Group.objects.get_or_create(name=ROLE_STATE_OFFICER)

        self.requester = user_model.objects.create_user(
            username="approval-requester",
            password="secure-test-pass-123",
        )
        self.requester.groups.add(group)
        self.requester.landsync_profile.assigned_state = "Test State"
        self.requester.landsync_profile.save()

        self.approver = user_model.objects.create_user(
            username="approval-reviewer",
            password="secure-test-pass-123",
        )
        self.approver.groups.add(group)
        self.approver.landsync_profile.assigned_state = "Test State"
        self.approver.landsync_profile.save()

        project = Project.objects.create(
            project_id="APPROVAL-PROJECT",
            name="Approval project",
            state="Test State",
            district="Test District",
        )
        owner = Landowner.objects.create(
            landowner_id="APPROVAL-OWNER",
            full_name="Approval owner",
            state="Test State",
            district="Test District",
        )
        parcel = LandParcel.objects.create(
            parcel_id="APPROVAL-PARCEL",
            survey_number="APPROVAL-SURVEY",
            project=project,
            state="Test State",
            district="Test District",
        )
        self.case = AcquisitionCase.objects.create(
            project=project,
            parcel=parcel,
            landowner=owner,
        )
        self.client.force_login(self.requester)

    def test_requester_can_send_and_assigned_reviewer_can_decide(self):
        create_url = reverse("acquisition:approval_create", args=[self.case.pk])
        response = self.client.post(
            create_url,
            {"title": "Compensation approval", "approver": self.approver.pk},
        )

        self.assertRedirects(response, reverse("acquisition:approvals"))
        approval = ApprovalRequest.objects.get()
        self.assertEqual(approval.requested_by, self.requester)
        self.assertEqual(approval.approver, self.approver)
        self.assertTrue(Alert.objects.filter(recipient=self.approver, category=Alert.Category.APPROVAL).exists())

        self.client.force_login(self.approver)
        response = self.client.post(
            reverse("acquisition:approval_decide", args=[approval.pk]),
            {"decision": ApprovalRequest.Decision.APPROVED, "reason": "Evidence reviewed"},
        )

        self.assertRedirects(response, reverse("acquisition:approvals"))
        approval.refresh_from_db()
        self.assertEqual(approval.decision, ApprovalRequest.Decision.APPROVED)
        self.assertTrue(Alert.objects.filter(recipient=self.requester, category=Alert.Category.APPROVAL).exists())

    def test_unassigned_user_cannot_decide_approval(self):
        approval = ApprovalRequest.objects.create(
            acquisition_case=self.case,
            title="Protected approval",
            requested_by=self.requester,
            approver=self.approver,
        )

        response = self.client.post(
            reverse("acquisition:approval_decide", args=[approval.pk]),
            {"decision": ApprovalRequest.Decision.APPROVED},
        )

        self.assertEqual(response.status_code, 403)
        approval.refresh_from_db()
        self.assertEqual(approval.decision, ApprovalRequest.Decision.PENDING)

    def test_objection_is_routed_and_can_be_reviewed(self):
        self.case.assigned_officer = self.approver
        self.case.save(update_fields=("assigned_officer",))
        response = self.client.post(
            reverse("acquisition:objection_create"),
            {
                "acquisition_case": self.case.pk,
                "landowner": self.case.landowner_id,
                "category": Objection.Category.VALUATION,
                "description": "Please review the valuation basis.",
            },
        )

        objection = Objection.objects.get()
        self.assertRedirects(response, reverse("acquisition:detail", args=[self.case.pk]))
        self.assertEqual(objection.assigned_officer, self.approver)

        self.client.force_login(self.approver)
        response = self.client.post(
            reverse("acquisition:objection_review", args=[objection.pk]),
            {
                "status": Objection.Status.UNDER_REVIEW,
                "assigned_officer": self.approver.pk,
                "resolution": "Valuation records are being checked.",
            },
        )

        self.assertRedirects(response, reverse("acquisition:objections"))
        objection.refresh_from_db()
        self.assertEqual(objection.status, Objection.Status.UNDER_REVIEW)
