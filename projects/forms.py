from django import forms

from .models import Project


class ProjectForm(forms.ModelForm):
    class Meta:
        model = Project
        fields = (
            "project_id", "name", "description", "category", "state", "district", "location", "department",
            "project_manager", "start_date", "target_completion_date", "budget", "estimated_land_area",
            "progress_percentage", "risk_score", "status",
        )
        widgets = {
            "description": forms.Textarea(attrs={"rows": 4}),
            "start_date": forms.DateInput(attrs={"type": "date"}),
            "target_completion_date": forms.DateInput(attrs={"type": "date"}),
        }

    def clean(self):
        data = super().clean()
        if data.get("start_date") and data.get("target_completion_date") and data["target_completion_date"] < data["start_date"]:
            self.add_error("target_completion_date", "Target completion cannot predate the project start.")
        return data
