from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import TestCase
from django.urls import reverse

from .models import Project


class GeographicScopeTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(username="state-officer", password="secure-test-pass-123")
        group, _ = Group.objects.get_or_create(name="STATE_OFFICER")
        self.user.groups.add(group)
        self.user.landsync_profile.assigned_state = "Scoped State"
        self.user.landsync_profile.save()
        Project.objects.create(project_id="SCOPED-1", name="Visible project", state="Scoped State", district="District A")
        Project.objects.create(project_id="OTHER-1", name="Hidden project", state="Other State", district="District B")

    def test_state_officer_cannot_read_other_state_projects(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse("projects:list"))
        self.assertContains(response, "Visible project")
        self.assertNotContains(response, "Hidden project")

    def test_project_pagination_preserves_search_and_status_filters(self):
        for index in range(2, 14):
            Project.objects.create(
                project_id=f"SCOPED-{index}",
                name=f"Visible project {index}",
                state="Scoped State",
                district="District A",
            )

        self.client.force_login(self.user)
        response = self.client.get(
            reverse("projects:list"),
            {"q": "Visible", "status": Project.Status.DRAFT},
        )

        self.assertContains(response, "?page=2&amp;q=Visible&amp;status=draft")
