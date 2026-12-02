from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import TestCase
from django.urls import reverse

from core.permissions import ROLE_STATE_OFFICER
from projects.models import Project

from .forms import VaultDocumentForm
from .models import VaultDocument
from .views import _documents_for


class DocumentVaultScopeTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="vault-state-officer",
            password="secure-test-pass-123",
        )
        self.user.groups.add(Group.objects.get_or_create(name=ROLE_STATE_OFFICER)[0])
        self.user.landsync_profile.assigned_state = "Assigned State"
        self.user.landsync_profile.save()

        self.in_scope_project = Project.objects.create(
            project_id="VAULT-IN",
            name="In scope",
            state="Assigned State",
            district="Assigned District",
        )
        self.out_of_scope_project = Project.objects.create(
            project_id="VAULT-OUT",
            name="Out of scope",
            state="Other State",
            district="Other District",
        )
        self.visible_document = VaultDocument.objects.create(
            title="In-scope evidence",
            category=VaultDocument.Category.OTHER,
            project=self.in_scope_project,
        )
        self.hidden_document = VaultDocument.objects.create(
            title="Out-of-scope evidence",
            category=VaultDocument.Category.OTHER,
            project=self.out_of_scope_project,
        )

    def test_document_list_and_download_are_geographically_scoped(self):
        visible_ids = set(_documents_for(self.user).values_list("pk", flat=True))
        self.assertIn(self.visible_document.pk, visible_ids)
        self.assertNotIn(self.hidden_document.pk, visible_ids)

        self.client.force_login(self.user)
        response = self.client.get(
            reverse("document_vault:download", args=[self.hidden_document.pk])
        )
        self.assertEqual(response.status_code, 404)

    def test_upload_form_only_offers_in_scope_linked_records(self):
        form = VaultDocumentForm(user=self.user)
        self.assertIn(self.in_scope_project, form.fields["project"].queryset)
        self.assertNotIn(self.out_of_scope_project, form.fields["project"].queryset)
