"""Append-only application audit recording."""
from django.db.models import Model
from django.forms.models import model_to_dict

from core.permissions import primary_role

from .models import AuditLog


def _json_safe_value(value):
    if isinstance(value, Model):
        return _json_safe_value(value.pk)
    if isinstance(value, (str, int, float, bool, type(None))):
        return value
    if isinstance(value, (list, tuple)):
        return [_json_safe_value(item) for item in value]
    if isinstance(value, dict):
        return {str(key): _json_safe_value(item) for key, item in value.items()}
    return str(value)


def _safe_model_data(instance):
    if not instance:
        return {}
    data = model_to_dict(instance)
    return {key: _json_safe_value(value) for key, value in data.items()}


def record_event(*, request=None, user=None, action, instance, previous_data=None, reason=""):
    actor = user or getattr(request, "user", None)
    ip_address = None
    if request:
        ip_address = request.META.get("REMOTE_ADDR")
    return AuditLog.objects.create(
        user=actor if getattr(actor, "is_authenticated", False) else None,
        role=primary_role(actor) if getattr(actor, "is_authenticated", False) else "",
        action=action,
        model_name=instance._meta.label,
        record_id=str(instance.pk),
        previous_data=previous_data or {},
        new_data=_safe_model_data(instance),
        ip_address=ip_address,
        reason=reason,
    )
