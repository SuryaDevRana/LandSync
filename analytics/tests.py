from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import TestCase
from django.urls import reverse

from core.permissions import ROLE_STATE_OFFICER
from projects.models import Project

from .services import decision_support_data


class RiskReportTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(username="auditor", password="secure-test-pass-123")
        group, _ = Group.objects.get_or_create(name="AUDITOR")
        self.user.groups.add(group)
        self.client.force_login(self.user)

    def test_csv_and_xlsx_reports_are_available_to_auditor(self):
        csv_response = self.client.get(reverse("analytics:risk_report", args=["csv"]))
        xlsx_response = self.client.get(reverse("analytics:risk_report", args=["xlsx"]))
        self.assertEqual(csv_response.status_code, 200)
        self.assertEqual(csv_response["Content-Type"], "text/csv")
        self.assertEqual(xlsx_response.status_code, 200)
        self.assertEqual(xlsx_response["Content-Type"], "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

    def test_decision_support_is_scoped_to_officer_geography(self):
        officer = get_user_model().objects.create_user(
            username="state-analyst",
            password="secure-test-pass-123",
        )
        group, _ = Group.objects.get_or_create(name=ROLE_STATE_OFFICER)
        officer.groups.add(group)
        officer.landsync_profile.assigned_state = "Scoped State"
        officer.landsync_profile.save()
        Project.objects.create(
            project_id="SCOPED-ANALYTICS",
            name="Scoped project",
            state="Scoped State",
            district="District A",
        )
        Project.objects.create(
            project_id="OTHER-ANALYTICS",
            name="Other project",
            state="Other State",
            district="District B",
        )

        data = decision_support_data(officer)

        self.assertEqual(data["portfolio"]["projects"], 1)
