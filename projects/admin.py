from django.contrib import admin

from .models import Project


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = ("project_id", "name", "state", "district", "status", "progress_percentage", "risk_score")
    list_filter = ("status", "category", "state")
    search_fields = ("project_id", "name", "district")

