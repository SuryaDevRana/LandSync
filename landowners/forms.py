from django import forms

from .models import Landowner


class LandownerForm(forms.ModelForm):
    class Meta:
        model = Landowner
        fields = (
            "landowner_id", "user", "full_name", "contact_number", "email", "address", "state", "district", "village",
            "verification_status", "preferred_notification_channel",
        )
        widgets = {"address": forms.Textarea(attrs={"rows": 3})}
