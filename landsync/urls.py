"""Top-level routes for the LANDSYNC platform."""
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("account/", include("accounts.urls")),
    path("", include("dashboard.urls")),
    path("projects/", include("projects.urls")),
    path("parcels/", include("parcels.urls")),
    path("landowners/", include("landowners.urls")),
    path("cases/", include("acquisition.urls")),
    path("workflows/", include("workflows.urls")),
    path("vault/", include("document_vault.urls")),
    path("compensation/", include("compensation.urls")),
    path("alerts/", include("notifications.urls")),
    path("intelligence/", include("analytics.urls")),
    path("audit/", include("audit.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

