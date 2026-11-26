from django.urls import path
from . import views

app_name = "parcels"
urlpatterns = [
    path("", views.parcel_list, name="list"), path("map/", views.geopulse_map, name="map"), path("map/data/", views.geopulse_data, name="map_data"), path("new/", views.parcel_create, name="create"),
    path("<int:pk>/", views.parcel_detail, name="detail"), path("<int:pk>/edit/", views.parcel_edit, name="edit"), path("<int:pk>/archive/", views.parcel_archive, name="archive"),
]
