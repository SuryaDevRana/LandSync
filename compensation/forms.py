from django import forms

from .models import CompensationRecord


class CompensationForm(forms.ModelForm):
    class Meta:
        model = CompensationRecord
        fields = ("acquisition_case", "parcel", "landowner", "assessed_value", "compensation_amount", "calculation_breakdown", "assessment_date", "approval_status", "payment_status", "payment_reference", "payment_date", "finance_officer", "remarks")
        widgets = {"assessment_date": forms.DateInput(attrs={"type": "date"}), "payment_date": forms.DateInput(attrs={"type": "date"}), "calculation_breakdown": forms.Textarea(attrs={"rows": 4}), "remarks": forms.Textarea(attrs={"rows": 3})}

    def clean(self):
        data = super().clean()
        case = data.get("acquisition_case")
        if case:
            if data.get("parcel") and data["parcel"].pk != case.parcel_id:
                self.add_error("parcel", "Compensation parcel must match the acquisition case.")
            if data.get("landowner") and data["landowner"].pk != case.landowner_id:
                self.add_error("landowner", "Compensation landowner must match the acquisition case.")
        return data
