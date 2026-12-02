"""
Run this every ~5 minutes via cron (Linux/Mac) to auto-post for any due
account. On Windows, Celery Beat (see poster/tasks.py) is the recommended
way to run this automatically instead — it doesn't depend on Windows Task
Scheduler's minute-repetition trigger, which has a known bug where it
silently stops repeating after ~1 day.

This command still works standalone for manual testing or Linux cron:
    python manage.py dispatch_due_posts
"""
from django.core.management.base import BaseCommand

from poster.services.scheduler import run_dispatch


class Command(BaseCommand):
    help = "Posts for every active LinkedIn account whose schedule (frequency + time slots) is due today."

    def handle(self, *args, **options):
        count = run_dispatch()
        if count == 0:
            self.stdout.write("No accounts due right now.")
        else:
            self.stdout.write(self.style.SUCCESS(f"Triggered {count} post(s)."))