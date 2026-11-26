from django.urls import path
from . import views

app_name = "workflows"
urlpatterns = [path("my-work/", views.my_work, name="my_work"), path("tasks/<int:pk>/", views.task_detail, name="task_detail"), path("stages/<int:pk>/complete/", views.stage_complete, name="stage_complete"), path("stages/<int:pk>/readiness/", views.stage_readiness, name="stage_readiness")]
