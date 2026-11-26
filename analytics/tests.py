from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import TestCase
from django.urls import reverse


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
