from django.urls import path
from . import views

app_name = "acquisition"
urlpatterns = [
    path("", views.case_list, name="list"), path("new/", views.case_create, name="create"), path("<int:pk>/", views.case_detail, name="detail"),
    path("objections/new/", views.objection_create, name="objection_create"), path("approvals/", views.approval_list, name="approvals"), path("approvals/<int:pk>/", views.approval_decide, name="approval_decide"),
]
