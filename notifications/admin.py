from django.contrib import admin

from .models import Alert


@admin.register(Alert)
class AlertAdmin(admin.ModelAdmin):
    list_display = ("title", "category", "priority", "project", "recipient", "is_read", "created_at")
    list_filter = ("category", "priority", "is_read")
    search_fields = ("title", "description", "project__project_id")
    list_select_related = ("project", "recipient")
