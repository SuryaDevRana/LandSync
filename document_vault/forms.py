from django import forms

from acquisition.models import AcquisitionCase
from core.permissions import scope_by_geography
from landowners.models import Landowner
from parcels.models import LandParcel
from projects.models import Project

from .models import VaultDocument


def scoped_document_links(user):
    return {
        "project": scope_by_geography(user, Project.objects.all()),
        "parcel": scope_by_geography(user, LandParcel.objects.all()),
        "landowner": scope_by_geography(user, Landowner.objects.all()),
        "acquisition_case": scope_by_geography(
            user,
            AcquisitionCase.objects.all(),
            state_field="parcel__state",
            district_field="parcel__district",
        ),
    }


class VaultDocumentForm(forms.ModelForm):
    class Meta:
        model = VaultDocument
        fields = ("title", "file", "category", "project", "parcel", "landowner", "acquisition_case", "status", "version", "verification_notes")
        widgets = {"verification_notes": forms.Textarea(attrs={"rows": 3})}

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        if user is not None:
            for field, queryset in scoped_document_links(user).items():
                self.fields[field].queryset = queryset

    def clean(self):
        cleaned = super().clean()
        case = cleaned.get("acquisition_case")
        project, parcel, owner = cleaned.get("project"), cleaned.get("parcel"), cleaned.get("landowner")
        if case:
            if project and project.pk != case.project_id:
                self.add_error("project", "Project must match the linked acquisition case.")
            if parcel and parcel.pk != case.parcel_id:
                self.add_error("parcel", "Parcel must match the linked acquisition case.")
            if owner and owner.pk != case.landowner_id:
                self.add_error("landowner", "Landowner must match the linked acquisition case.")
        return cleaned
