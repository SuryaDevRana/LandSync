from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import TestCase
from django.urls import reverse

from core.permissions import ROLE_STATE_OFFICER
from projects.models import Project

from .forms import LandParcelForm
from .models import LandParcel


class GeoPulseDataTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="map-officer",
            password="secure-test-pass-123",
        )
        group, _ = Group.objects.get_or_create(name=ROLE_STATE_OFFICER)
        self.user.groups.add(group)
        self.user.landsync_profile.assigned_state = "West State"
        self.user.landsync_profile.save()
        self.client.force_login(self.user)

        self.project = Project.objects.create(
            project_id="MAP-WEST",
            name="West State project",
            state="West State",
            district="West District",
        )
        self.parcel = LandParcel.objects.create(
            parcel_id="MAP-PARCEL-1",
            survey_number="SURVEY-1",
            project=self.project,
            state="West State",
            district="West District",
            village="Old Village",
            latitude="19.076000",
            longitude="72.877700",
            acquisition_status=LandParcel.AcquisitionStatus.IN_PROGRESS,
        )
        east_project = Project.objects.create(
            project_id="MAP-EAST",
            name="East State project",
            state="East State",
            district="East District",
        )
        LandParcel.objects.create(
            parcel_id="MAP-PARCEL-2",
            survey_number="SURVEY-2",
            project=east_project,
            state="East State",
            district="East District",
            latitude="22.572600",
            longitude="88.363900",
            acquisition_status=LandParcel.AcquisitionStatus.IN_PROGRESS,
        )

    def test_map_data_refreshes_current_geo_scoped_records(self):
        url = reverse("parcels:map_data")
        response = self.client.get(
            url,
            {
                "project": self.project.pk,
                "status": LandParcel.AcquisitionStatus.IN_PROGRESS,
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn("no-store", response.headers["Cache-Control"])
        self.assertEqual(
            [point["id"] for point in response.json()["points"]],
            ["MAP-PARCEL-1"],
        )

        self.parcel.village = "Updated Village"
        self.parcel.acquisition_status = LandParcel.AcquisitionStatus.COMPLETED
        self.parcel.save(update_fields=("village", "acquisition_status", "updated_at"))
        refreshed = self.client.get(
            url,
            {
                "project": self.project.pk,
                "status": LandParcel.AcquisitionStatus.COMPLETED,
            },
        )

        self.assertEqual(len(refreshed.json()["points"]), 1)
        self.assertEqual(refreshed.json()["points"][0]["village"], "Updated Village")

    def test_map_page_keeps_selected_filters_and_refresh_url(self):
        response = self.client.get(
            reverse("parcels:map"),
            {
                "project": self.project.pk,
                "status": LandParcel.AcquisitionStatus.IN_PROGRESS,
            },
        )

        self.assertContains(response, 'data-refresh-url="/parcels/map/data/"')
        self.assertContains(response, f'<option value="{self.project.pk}" selected>')
        self.assertContains(response, 'option value="in_progress" selected')

    def test_parcel_form_includes_map_picker_and_coordinate_fields(self):
        response = self.client.get(reverse("parcels:create"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'id="parcel-location-map"')
        self.assertContains(response, 'id="id_latitude"')
        self.assertContains(response, 'id="id_longitude"')
        self.assertContains(response, "Click the map or drag the pin.")

    def test_newly_saved_coordinates_are_available_to_live_map(self):
        response = self.client.post(
            reverse("parcels:create"),
            {
                "parcel_id": "MAP-PARCEL-NEW",
                "survey_number": "SURVEY-NEW",
                "project": self.project.pk,
                "state": "West State",
                "district": "West District",
                "area": "1.50",
                "area_unit": "acre",
                "land_type": "agricultural",
                "latitude": "18.520430",
                "longitude": "73.856744",
                "ownership_status": "unverified",
                "verification_status": "pending",
                "acquisition_status": "in_progress",
                "compensation_status": "pending",
                "risk_level": "low",
            },
        )
        self.assertEqual(
            response.status_code,
            302,
            response.context["form"].errors if response.context and "form" in response.context else response.content[:500],
        )
        parcel = LandParcel.objects.get(parcel_id="MAP-PARCEL-NEW")
        self.assertRedirects(response, reverse("parcels:detail", args=[parcel.pk]))
        response = self.client.get(reverse("parcels:map_data"))
        points = {point["id"]: point for point in response.json()["points"]}

        self.assertEqual(response.status_code, 200)
        self.assertEqual(points[parcel.parcel_id]["lat"], 18.52043)
        self.assertEqual(points[parcel.parcel_id]["lng"], 73.856744)
        self.assertEqual(points[parcel.parcel_id]["area_unit"], "acre")

    def test_coordinate_fields_reject_values_outside_the_globe(self):
        form = LandParcelForm(data={"latitude": "90.000001", "longitude": "180.000001"})

        self.assertFalse(form.is_valid())
        self.assertIn("Latitude must be between -90 and 90 degrees.", form.errors["latitude"])
        self.assertIn("Longitude must be between -180 and 180 degrees.", form.errors["longitude"])
