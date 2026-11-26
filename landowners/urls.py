from django.urls import path
from . import views

app_name = "landowners"
urlpatterns = [
    path("", views.landowner_list, name="list"), path("new/", views.landowner_create, name="create"),
    path("<int:pk>/", views.landowner_detail, name="detail"), path("<int:pk>/edit/", views.landowner_edit, name="edit"),
]
