from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import TestCase
from django.urls import reverse

from acquisition.models import AcquisitionCase
from compensation.models import CompensationRecord
from core.permissions import ROLE_STATE_OFFICER
from landowners.models import Landowner
from parcels.models import LandParcel
from projects.models import Project


class CompensationGeographicScopeTests(TestCase):
    def setUp(self):
        self.officer = get_user_model().objects.create_user(
            username="finance-scope-officer",
            password="secure-test-pass-123",
        )
        group, _ = Group.objects.get_or_create(name=ROLE_STATE_OFFICER)
        self.officer.groups.add(group)
        self.officer.landsync_profile.assigned_state = "Scoped State"
        self.officer.landsync_profile.save()
        self.client.force_login(self.officer)

    def _create_compensation_record(self, prefix, state, district):
        project = Project.objects.create(
            project_id=f"{prefix}-PROJECT",
            name=f"{prefix} project",
            state=state,
            district=district,
        )
        owner = Landowner.objects.create(
            landowner_id=f"{prefix}-OWNER",
            full_name=f"{prefix} owner",
            state=state,
            district=district,
        )
        parcel = LandParcel.objects.create(
            parcel_id=f"{prefix}-PARCEL",
            survey_number=f"{prefix}-SURVEY",
            project=project,
            state=state,
            district=district,
        )
        case = AcquisitionCase.objects.create(
            project=project,
            parcel=parcel,
            landowner=owner,
        )
        return CompensationRecord.objects.create(
            acquisition_case=case,
            parcel=parcel,
            landowner=owner,
        )

    def test_compensation_list_only_shows_records_in_assigned_state(self):
        self._create_compensation_record("SCOPE", "Scoped State", "District A")
        self._create_compensation_record("OTHER", "Other State", "District B")

        response = self.client.get(reverse("compensation:list"))

        self.assertContains(response, "SCOPE owner")
        self.assertNotContains(response, "OTHER owner")
