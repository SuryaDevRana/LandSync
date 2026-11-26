from django.contrib import admin

from .models import Landowner


@admin.register(Landowner)
class LandownerAdmin(admin.ModelAdmin):
    list_display = ("landowner_id", "full_name", "district", "verification_status", "user")
    search_fields = ("landowner_id", "full_name", "contact_number", "email")
    list_filter = ("verification_status", "state")
