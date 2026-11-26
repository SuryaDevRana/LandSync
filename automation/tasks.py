"""Celery entry points. They are activated when Celery/Redis is configured."""
try:
    from celery import shared_task
except ImportError:  # Allows Django core features to run before automation extras are installed.
    def shared_task(*args, **kwargs):
        def decorator(function):
            return function
        return decorator

from workflows.services import process_deadlines


@shared_task(name="automation.process_deadlines")
def process_deadlines_task():
    return process_deadlines()
