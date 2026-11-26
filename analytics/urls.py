from django.urls import path
from . import views

app_name = "analytics"
urlpatterns = [path("", views.decision_support, name="decision_support"), path("reports/risk.<str:output>", views.risk_report, name="risk_report")]
