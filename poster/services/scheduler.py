"""
Core "which accounts are due right now?" logic. Kept separate from both
the management command and the Celery task so there's exactly one place
this logic lives — both entry points just call run_dispatch().
"""
import logging
import random
import threading
from datetime import datetime, timedelta

from django.utils import timezone

from ..models import LinkedInAccount, GeneratedPost
from .post_pipeline import generate_and_post

logger = logging.getLogger("poster")


def _run_one(account_id: int, slot: str):
    post = generate_and_post(account_id, slot_time=slot)
    logger.info(
        "account %s slot %s: %s%s",
        account_id, slot, post.status,
        f" ({post.error_message})" if post.error_message else "",
    )
    return post


def run_dispatch() -> int:
    """
    Finds every active, connected account with a due posting slot (respecting
    each account's frequency-in-days and per-slot dedup) and fires them in
    parallel threads. Returns the number of posts that were triggered.
    """
    now = timezone.localtime()
    today = now.date()
    threads = []

    for account in LinkedInAccount.objects.filter(is_active=True):
        if not account.is_connected or not account.posting_times:
            continue

        # --- frequency gate: is TODAY an eligible posting day at all? ---
        last_date = account.most_recent_post_date()
        if last_date is not None:
            days_since = (today - last_date).days
            if days_since < account.frequency_days:
                continue  # not due yet under this account's frequency

        # --- per time-slot check (multiple posts/day supported) ---
        for slot in account.posting_times:
            try:
                slot_hour, slot_minute = map(int, slot.split(":"))
            except (ValueError, AttributeError):
                continue

            already_posted_this_slot_today = account.posts.filter(
                scheduled_for__date=today,
                slot_time=slot,
                status__in=[GeneratedPost.Status.POSTED, GeneratedPost.Status.GENERATING],
            ).exists()
            if already_posted_this_slot_today:
                continue

            jitter = random.randint(0, account.posting_window_minutes)
            base_dt = datetime.combine(today, datetime.min.time().replace(hour=slot_hour, minute=slot_minute))
            target_dt = base_dt + timedelta(minutes=jitter)
            if timezone.is_naive(target_dt):
                target_dt = timezone.make_aware(target_dt, now.tzinfo)

            if now >= target_dt:
                logger.info("Posting for '%s' (%s) — slot %s…", account.display_name, account.topic, slot)
                t = threading.Thread(target=_run_one, args=(account.id, slot), daemon=False)
                t.start()
                threads.append(t)

    # Wait for every launched post to finish before returning — otherwise a
    # cron/Celery worker shutdown could kill mid-flight threads.
    for t in threads:
        t.join()

    return len(threads)