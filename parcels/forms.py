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
        }

    def clean_geojson_boundary(self):
        value = self.cleaned_data.get("geojson_boundary")
        if value and not isinstance(value, dict):
            raise forms.ValidationError("Provide a valid GeoJSON object.")
        return value
