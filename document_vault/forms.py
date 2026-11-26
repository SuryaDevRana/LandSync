from django import forms

from .models import VaultDocument


class VaultDocumentForm(forms.ModelForm):
    class Meta:
        model = VaultDocument
        fields = ("title", "file", "category", "project", "parcel", "landowner", "acquisition_case", "status", "version", "verification_notes")
        widgets = {"verification_notes": forms.Textarea(attrs={"rows": 3})}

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
