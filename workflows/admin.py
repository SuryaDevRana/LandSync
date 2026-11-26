from django.contrib import admin

from .models import WorkflowTask


@admin.register(WorkflowTask)
class WorkflowTaskAdmin(admin.ModelAdmin):
    list_display = ("title", "project", "task_type", "status", "priority", "due_date", "assigned_to")
    list_filter = ("status", "priority", "task_type")
    search_fields = ("title", "project__project_id", "project__name")
    list_select_related = ("project", "assigned_to")

