from django import forms

from .models import AcquisitionCase, ApprovalRequest, Objection


class AcquisitionCaseForm(forms.ModelForm):
    class Meta:
        model = AcquisitionCase
        fields = ("project", "parcel", "landowner", "assigned_officer", "due_date", "remarks")
        widgets = {"due_date": forms.DateInput(attrs={"type": "date"}), "remarks": forms.Textarea(attrs={"rows": 3})}

    def clean(self):
        data = super().clean()
        parcel, owner, project = data.get("parcel"), data.get("landowner"), data.get("project")
        if parcel and project and parcel.project_id != project.pk:
            self.add_error("parcel", "The selected parcel must belong to the selected project.")
        if parcel and owner and not parcel.owners.filter(pk=owner.pk).exists():
            self.add_error("landowner", "Link this landowner to the parcel before registering the case.")
        return data


class ObjectionForm(forms.ModelForm):
    class Meta:
        model = Objection
        fields = ("acquisition_case", "landowner", "category", "description")
        widgets = {"description": forms.Textarea(attrs={"rows": 5})}

    def clean(self):
        data = super().clean()
        case, owner = data.get("acquisition_case"), data.get("landowner")
        if case and owner and case.landowner_id != owner.pk:
            self.add_error("landowner", "The objection landowner must match the acquisition case.")
        return data


class ObjectionReviewForm(forms.ModelForm):
    class Meta:
        model = Objection
        fields = ("status", "assigned_officer", "resolution")
        widgets = {"resolution": forms.Textarea(attrs={"rows": 4})}


class ApprovalDecisionForm(forms.ModelForm):
    class Meta:
        model = ApprovalRequest
        fields = ("decision", "reason")
        widgets = {"reason": forms.Textarea(attrs={"rows": 3})}


class ApprovalRequestForm(forms.ModelForm):
    class Meta:
        model = ApprovalRequest
        fields = ("title", "approver")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["approver"].required = True
