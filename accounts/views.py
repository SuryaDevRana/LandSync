from django.contrib import messages
from django.contrib.auth import get_user_model, login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView
from django.contrib.auth.models import Group
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render

from audit.models import AuditLog
from audit.services import record_event
from core.permissions import ROLE_SUPER_ADMIN, has_any_role

from .forms import ProfileForm, RegistrationForm, ROLE_CHOICES, UserManagementForm


class LandSyncLoginView(LoginView):
    template_name = "accounts/login.html"
    redirect_authenticated_user = True


def register(request):
    if request.user.is_authenticated:
        return redirect("dashboard:overview")
    form = RegistrationForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        citizen_group, _ = Group.objects.get_or_create(name="CITIZEN")
        user.groups.add(citizen_group)
        login(request, user, backend="django.contrib.auth.backends.ModelBackend")
        messages.success(
            request,
            "Your account is ready. Operational access will appear after an administrator assigns your role and location.",
        )
        return redirect("dashboard:overview")
    return render(request, "accounts/register.html", {"form": form})


@login_required
def profile(request):
    form = ProfileForm(request.POST or None, instance=request.user.landsync_profile, user=request.user)
    if request.method == "POST" and form.is_valid():
        profile = form.save()
        record_event(request=request, action=AuditLog.Action.UPDATE, instance=profile)
        messages.success(request, "Your profile has been updated.")
        return redirect("accounts:profile")
    return render(request, "crud/form.html", {"form": form, "title": "My profile", "subtitle": "Account and notification preferences", "cancel_url": "dashboard:overview"})


@login_required
def user_list(request):
    if not has_any_role(request.user, ROLE_SUPER_ADMIN):
        return render(request, "errors/forbidden.html", status=403)
    users = get_user_model().objects.select_related("landsync_profile").prefetch_related("groups").order_by("username")
    query = request.GET.get("q", "").strip()
    selected_role = request.GET.get("role", "").strip()
    status = request.GET.get("status", "").strip()

    if query:
        users = users.filter(
            Q(username__icontains=query)
            | Q(first_name__icontains=query)
            | Q(last_name__icontains=query)
            | Q(email__icontains=query)
        )

    role_options = dict(ROLE_CHOICES)
    for role_name in Group.objects.order_by("name").values_list("name", flat=True):
        role_options.setdefault(role_name, role_name.replace("_", " ").title())
    if selected_role in role_options:
        users = users.filter(groups__name=selected_role)
    else:
        selected_role = ""

    if status == "active":
        users = users.filter(is_active=True)
    elif status == "inactive":
        users = users.filter(is_active=False)

    context = {
        "users": Paginator(users.distinct(), 20).get_page(request.GET.get("page")),
        "title": "User management",
        "subtitle": "Manage account access, roles, and geographic assignments.",
        "query": query,
        "selected_role": selected_role,
        "status": status if status in {"active", "inactive"} else "",
        "role_options": sorted(role_options.items(), key=lambda choice: choice[1].lower()),
    }
    return render(request, "accounts/user_list.html", context)


@login_required
def user_edit(request, pk):
    if not has_any_role(request.user, ROLE_SUPER_ADMIN):
        return render(request, "errors/forbidden.html", status=403)
    account = get_object_or_404(get_user_model(), pk=pk)
    form = UserManagementForm(request.POST or None, instance=account)
    if request.method == "POST" and form.is_valid():
        account = form.save()
        record_event(request=request, action=AuditLog.Action.PERMISSION_CHANGE, instance=account, reason="Roles or geographic assignment updated.")
        messages.success(request, "User access settings updated.")
        return redirect("accounts:user_list")
    return render(request, "crud/form.html", {"form": form, "title": f"Access settings · {account.username}", "subtitle": "Role and geographic assignment", "cancel_url": "accounts:user_list"})
