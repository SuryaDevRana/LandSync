from datetime import timedelta

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from django.contrib.auth.models import Group
from django.contrib.auth import get_user_model

from parcels.models import LandParcel
from projects.models import Project
from workflows.models import WorkflowTask


class DashboardOverviewTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(username="national-admin", password="secure-test-pass-123")
        group, _ = Group.objects.get_or_create(name="SUPER_ADMIN")
        self.user.groups.add(group)
        self.project = Project.objects.create(
            project_id="DEMO-001",
            name="Demo Corridor",
            state="Example State",
            district="Example District",
            status=Project.Status.IN_PROGRESS,
            progress_percentage=40,
        )
        LandParcel.objects.create(
            parcel_id="PAR-001",
            survey_number="42/A",
            project=self.project,
            state="Example State",
            district="Example District",
            verification_status=LandParcel.VerificationStatus.VERIFIED,
        )
        WorkflowTask.objects.create(
            title="Compensation review",
            project=self.project,
            task_type=WorkflowTask.TaskType.COMPENSATION,
            status=WorkflowTask.Status.UNDER_REVIEW,
            due_date=timezone.now() - timedelta(days=1),
        )

    def test_overview_uses_database_metrics(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse("dashboard:overview"))

        self.assertEqual(response.status_code, 200)
        metrics = {item["label"]: item["value"] for item in response.context["metrics"]}
        self.assertEqual(metrics["Total projects"], 1)
        self.assertEqual(metrics["Land parcels"], 1)
        self.assertEqual(metrics["Verified parcels"], 1)
        self.assertEqual(metrics["Pending approvals"], 1)
        self.assertEqual(metrics["Compensation pending"], 1)
        self.assertEqual(metrics["Overdue cases"], 1)
        self.assertContains(response, "NATIONAL LAND INTELLIGENCE PLATFORM")

    def test_overview_requires_authentication(self):
        self.client.logout()
        response = self.client.get(reverse("dashboard:overview"))
        self.assertRedirects(response, f"{reverse('accounts:login')}?next={reverse('dashboard:overview')}")

    def test_public_home_is_not_the_login_page(self):
        response = self.client.get(reverse("dashboard:home"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "From parcel to progress.")
        self.assertContains(response, reverse("accounts:register"))
        self.assertNotContains(response, self.project.name)

    def test_authenticated_home_redirects_to_operational_dashboard(self):
        self.client.force_login(self.user)

        response = self.client.get(reverse("dashboard:home"))

        self.assertRedirects(response, reverse("dashboard:overview"))

    def test_registration_creates_limited_account_and_opens_dashboard(self):
        response = self.client.post(
            reverse("accounts:register"),
            {
                "username": "new-officer",
                "first_name": "New",
                "last_name": "Officer",
                "email": "new@example.com",
                "password1": "Strong-test-pass-234!",
                "password2": "Strong-test-pass-234!",
            },
        )

        self.assertRedirects(response, reverse("dashboard:overview"))
        new_user = get_user_model().objects.get(username="new-officer")
        self.assertTrue(new_user.is_authenticated)
        self.assertEqual(list(new_user.groups.values_list("name", flat=True)), ["CITIZEN"])
        self.assertEqual(new_user.landsync_profile.assigned_state, "")
        self.assertEqual(new_user.landsync_profile.assigned_district, "")

        dashboard = self.client.get(reverse("dashboard:overview"))
        metrics = {item["label"]: item["value"] for item in dashboard.context["metrics"]}
        self.assertEqual(metrics["Total projects"], 0)
        self.assertEqual(self.client.get(reverse("projects:list")).status_code, 403)

    def test_registration_rejects_duplicate_email(self):
        get_user_model().objects.create_user(
            username="existing",
            email="duplicate@example.com",
            password="secure-test-pass-123",
        )

        response = self.client.post(
            reverse("accounts:register"),
            {
                "username": "new-officer",
                "first_name": "New",
                "last_name": "Officer",
                "email": "DUPLICATE@example.com",
                "password1": "Strong-test-pass-234!",
                "password2": "Strong-test-pass-234!",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "An account with this email already exists.")

