from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth import get_user_model

from .models import UserProfile


class ProfileForm(forms.ModelForm):
    first_name = forms.CharField(max_length=150, required=False)
    last_name = forms.CharField(max_length=150, required=False)
    email = forms.EmailField(required=False)

    class Meta:
        model = UserProfile
        fields = ("phone_number", "assigned_state", "assigned_district", "preferred_notification_channel")

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user or self.instance.user
        for field in ("first_name", "last_name", "email"):
            self.fields[field].initial = getattr(self.user, field)

    def save(self, commit=True):
        profile = super().save(commit=False)
        for field in ("first_name", "last_name", "email"):
            setattr(self.user, field, self.cleaned_data[field])
        if commit:
            self.user.save(update_fields=("first_name", "last_name", "email"))
            profile.save()
        return profile


class RegistrationForm(UserCreationForm):
    first_name = forms.CharField(max_length=150, label="First name")
    last_name = forms.CharField(max_length=150, label="Last name")
    email = forms.EmailField()

    class Meta(UserCreationForm.Meta):
        model = get_user_model()
        fields = ("username", "first_name", "last_name", "email")

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        user_model = get_user_model()
        if user_model.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("An account with this email already exists.")
        return email


class UserManagementForm(forms.ModelForm):
    roles = forms.MultipleChoiceField(required=False, choices=())
    assigned_state = forms.CharField(max_length=80, required=False)
    assigned_district = forms.CharField(max_length=80, required=False)

    class Meta:
        model = get_user_model()
        fields = ("username", "first_name", "last_name", "email", "is_active")

    def __init__(self, *args, **kwargs):
        from django.contrib.auth.models import Group
        super().__init__(*args, **kwargs)
        self.fields["roles"].choices = [(group.name, group.name.replace("_", " ").title()) for group in Group.objects.all().order_by("name")]
        if self.instance.pk:
            self.fields["roles"].initial = self.instance.groups.values_list("name", flat=True)
            profile, _ = UserProfile.objects.get_or_create(user=self.instance)
            self.fields["assigned_state"].initial = profile.assigned_state
            self.fields["assigned_district"].initial = profile.assigned_district

    def save(self, commit=True):
        from django.contrib.auth.models import Group
        user = super().save(commit=commit)
        if commit:
            user.groups.set(Group.objects.filter(name__in=self.cleaned_data["roles"]))
            profile, _ = UserProfile.objects.get_or_create(user=user)
            profile.assigned_state = self.cleaned_data["assigned_state"]
            profile.assigned_district = self.cleaned_data["assigned_district"]
            profile.save()
        return user
