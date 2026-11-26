"""Role and geographic access helpers used by LANDSYNC views and services."""
from django.core.exceptions import PermissionDenied


ROLE_SUPER_ADMIN = "SUPER_ADMIN"
ROLE_NATIONAL_ADMIN = "NATIONAL_ADMIN"
ROLE_STATE_OFFICER = "STATE_OFFICER"
ROLE_DISTRICT_OFFICER = "DISTRICT_OFFICER"
ROLE_VERIFICATION_OFFICER = "LAND_VERIFICATION_OFFICER"
ROLE_FINANCE_OFFICER = "FINANCE_OFFICER"
ROLE_AUDITOR = "AUDITOR"
ROLE_CITIZEN = "CITIZEN"

PRIVILEGED_ROLES = {
    ROLE_SUPER_ADMIN,
    ROLE_NATIONAL_ADMIN,
    ROLE_STATE_OFFICER,
    ROLE_DISTRICT_OFFICER,
    ROLE_VERIFICATION_OFFICER,
    ROLE_FINANCE_OFFICER,
    ROLE_AUDITOR,
}


def user_roles(user):
    if not user.is_authenticated:
        return set()
    if user.is_superuser:
        return {ROLE_SUPER_ADMIN}
    return set(user.groups.values_list("name", flat=True))


def has_any_role(user, *roles):
    return bool(user_roles(user).intersection(roles))


def primary_role(user):
    roles = user_roles(user)
    priority = (
        ROLE_SUPER_ADMIN,
        ROLE_NATIONAL_ADMIN,
        ROLE_STATE_OFFICER,
        ROLE_DISTRICT_OFFICER,
        ROLE_VERIFICATION_OFFICER,
        ROLE_FINANCE_OFFICER,
        ROLE_AUDITOR,
        ROLE_CITIZEN,
    )
    return next((role for role in priority if role in roles), "UNASSIGNED")


def profile_for(user):
    return getattr(user, "landsync_profile", None)


def scope_by_geography(user, queryset, state_field="state", district_field="district"):
    """Limit records to the officer's configured state/district boundary."""
    roles = user_roles(user)
    if user.is_superuser or roles.intersection({ROLE_SUPER_ADMIN, ROLE_NATIONAL_ADMIN, ROLE_AUDITOR, ROLE_FINANCE_OFFICER}):
        return queryset
    profile = profile_for(user)
    if not profile:
        return queryset.none()
    filters = {}
    if ROLE_STATE_OFFICER in roles and profile.assigned_state:
        filters[state_field] = profile.assigned_state
    elif ROLE_DISTRICT_OFFICER in roles and profile.assigned_district:
        filters[district_field] = profile.assigned_district
    elif roles.intersection({ROLE_VERIFICATION_OFFICER, ROLE_CITIZEN}):
        if profile.assigned_district:
            filters[district_field] = profile.assigned_district
        elif profile.assigned_state:
            filters[state_field] = profile.assigned_state
        else:
            return queryset.none()
    return queryset.filter(**filters) if filters else queryset.none()


def require_role(user, *roles):
    if not has_any_role(user, *roles):
        raise PermissionDenied("Your role is not authorized for this action.")

