from django.contrib import admin

from .models import LandParcel


@admin.register(LandParcel)
class LandParcelAdmin(admin.ModelAdmin):
    list_display = ("parcel_id", "survey_number", "project", "district", "verification_status", "acquisition_status", "compensation_status")
    list_filter = ("verification_status", "acquisition_status", "state")
    search_fields = ("parcel_id", "survey_number", "village")

