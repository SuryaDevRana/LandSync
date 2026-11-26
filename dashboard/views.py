from django.shortcuts import redirect, render
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_GET

from .services import get_dashboard_context


@require_GET
def home(request):
    """Show the public product overview without exposing operational records."""
    if request.user.is_authenticated:
        return redirect("dashboard:overview")
    return render(request, "dashboard/home.html")


@require_GET
@login_required
def overview(request):
    """Render the database-backed LANDSYNC portfolio overview."""
    return render(request, "dashboard/overview.html", get_dashboard_context(request.user))

