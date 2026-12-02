"""
Celery Beat calls dispatch_due_posts_task every 5 minutes (see
CELERY_BEAT_SCHEDULE in settings.py). This is the recommended way to run
scheduling — unlike Windows Task Scheduler's minute-repetition trigger,
Celery Beat's own internal clock doesn't stop repeating after a day.
"""
from celery import shared_task

from .services.scheduler import run_dispatch


@shared_task
def dispatch_due_posts_task():
    count = run_dispatch()
    return f"Triggered {count} post(s)."