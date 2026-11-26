from django import forms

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
