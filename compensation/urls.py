from django.urls import path
from . import views

app_name = "compensation"
urlpatterns = [path("", views.compensation_list, name="list"), path("new/", views.compensation_create, name="create"), path("<int:pk>/", views.compensation_detail, name="detail"), path("<int:pk>/edit/", views.compensation_edit, name="edit")]
