from django import forms
from django.contrib.auth import get_user_model
from django.db.models import Q

from core.permissions import ROLE_DISTRICT_OFFICER, ROLE_NATIONAL_ADMIN, ROLE_STATE_OFFICER, ROLE_SUPER_ADMIN, user_roles
from .models import TaskComment, WorkflowTask


class TaskCommentForm(forms.ModelForm):
    class Meta:
        model = TaskComment
        fields = ("body",)
        widgets = {"body": forms.Textarea(attrs={"rows": 2, "placeholder": "Add a governed work note…"})}


class TaskUpdateForm(forms.ModelForm):
    class Meta:
        model = WorkflowTask
        fields = ("status", "priority", "assigned_to", "due_date", "description")
        widgets = {"due_date": forms.DateTimeInput(attrs={"type": "datetime-local"}), "description": forms.Textarea(attrs={"rows": 3})}

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        if user is None:
            return
        roles = user_roles(user)
        users = get_user_model().objects.filter(is_active=True)
        if user.is_superuser or roles.intersection({ROLE_SUPER_ADMIN, ROLE_NATIONAL_ADMIN}):
            eligible = users.filter(
                Q(is_superuser=True)
                | Q(groups__name__in=(ROLE_SUPER_ADMIN, ROLE_NATIONAL_ADMIN, ROLE_STATE_OFFICER, ROLE_DISTRICT_OFFICER))
            )
        else:
            profile = getattr(user, "landsync_profile", None)
            if ROLE_STATE_OFFICER in roles and profile and profile.assigned_state:
                eligible = users.filter(
                    groups__name__in=(ROLE_STATE_OFFICER, ROLE_DISTRICT_OFFICER),
                    landsync_profile__assigned_state=profile.assigned_state,
                )
            elif ROLE_DISTRICT_OFFICER in roles and profile and profile.assigned_district:
                eligible = users.filter(
                    groups__name=ROLE_DISTRICT_OFFICER,
                    landsync_profile__assigned_district=profile.assigned_district,
                )
            else:
                eligible = users.none()
        self.fields["assigned_to"].queryset = eligible.distinct()
