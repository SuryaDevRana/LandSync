from django import forms

from .models import LandParcel


class LandParcelForm(forms.ModelForm):
    class Meta:
        model = LandParcel
        fields = (
            "parcel_id", "survey_number", "project", "state", "district", "tehsil", "village", "area", "area_unit",
            "land_type", "land_use", "latitude", "longitude", "geojson_boundary", "ownership_status", "verification_status",
            "acquisition_status", "compensation_status", "risk_level", "assigned_officer", "registration_date", "remarks", "owners",
        )
        widgets = {
            "registration_date": forms.DateInput(attrs={"type": "date"}),
            "remarks": forms.Textarea(attrs={"rows": 3}),
            "geojson_boundary": forms.Textarea(attrs={"rows": 4, "placeholder": "Optional valid GeoJSON boundary"}),
            "owners": forms.SelectMultiple(attrs={"size": 5}),
            "latitude": forms.NumberInput(
                attrs={"step": "any", "min": "-90", "max": "90", "placeholder": "e.g. 19.076000"}
            ),
            "longitude": forms.NumberInput(
                attrs={"step": "any", "min": "-180", "max": "180", "placeholder": "e.g. 72.877700"}
            ),
        }

    def clean_latitude(self):
        latitude = self.cleaned_data.get("latitude")
        if latitude is not None and not -90 <= latitude <= 90:
            raise forms.ValidationError("Latitude must be between -90 and 90 degrees.")
        return latitude

    def clean_longitude(self):
        longitude = self.cleaned_data.get("longitude")
        if longitude is not None and not -180 <= longitude <= 180:
            raise forms.ValidationError("Longitude must be between -180 and 180 degrees.")
        return longitude

    def clean_geojson_boundary(self):
        value = self.cleaned_data.get("geojson_boundary")
        if value and not isinstance(value, dict):
            raise forms.ValidationError("Provide a valid GeoJSON object.")
        return value
