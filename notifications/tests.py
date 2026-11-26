from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import Alert


class AlertCenterPresentationTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="alert-viewer",
            password="secure-test-pass-123",
        )
        self.client.force_login(self.user)

    def test_alert_center_uses_current_page_navigation_and_heading(self):
        Alert.objects.create(
            title="Approval is waiting",
            description="Review the latest project submission.",
            category=Alert.Category.APPROVAL,
            priority=Alert.Priority.HIGH,
            recipient=self.user,
        )

        response = self.client.get(reverse("notifications:center"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["title"], "Alert Center")
        self.assertEqual(response.context["shown_count"], 1)
        self.assertContains(response, 'aria-current="page"')
        self.assertContains(response, "Recent notifications")
        self.assertContains(response, "Approval is waiting")

    def test_empty_alert_center_has_clear_inbox_state(self):
        response = self.client.get(reverse("notifications:center"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Your inbox is clear")
