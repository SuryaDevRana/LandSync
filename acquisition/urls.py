from django.urls import path
from . import views

app_name = "acquisition"
urlpatterns = [
    path("", views.case_list, name="list"), path("new/", views.case_create, name="create"), path("<int:pk>/", views.case_detail, name="detail"),
    path("objections/", views.objection_list, name="objections"), path("objections/new/", views.objection_create, name="objection_create"), path("objections/<int:pk>/review/", views.objection_review, name="objection_review"),
    path("approvals/", views.approval_list, name="approvals"), path("approvals/<int:pk>/", views.approval_decide, name="approval_decide"), path("<int:case_pk>/approval/new/", views.approval_create, name="approval_create"),
]
