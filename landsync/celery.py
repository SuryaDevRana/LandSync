"""Celery application configuration for scheduled LANDSYNC automation."""
import os

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "landsync.settings")

try:
    from celery import Celery
except ImportError:
    app = None
else:
    app = Celery("landsync")
    app.config_from_object("django.conf:settings", namespace="CELERY")
    app.autodiscover_tasks()
    app.conf.beat_schedule = {
        "landsync-deadline-monitor": {
            "task": "automation.process_deadlines",
            "schedule": 60 * 60 * 6,
        }
    }
