from __future__ import annotations

from datetime import datetime
from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.cron import CronTrigger

from .config import get_settings
from .services.ingest import run_ingest
from .services.emailer import send_email_if_any


def _job_wrapper():
    digest, counters = run_ingest()
    sent = send_email_if_any(digest)
    print(
        f"[{datetime.now().isoformat(timespec='seconds')}] ingest done: albums={counters['albums']}, "
        f"tracks={counters['tracks']}, email_sent={sent}"
    )


def run_scheduler():
    settings = get_settings()
    hour, minute = map(int, settings.SCHEDULE_TIME.split(":"))
    tz = settings.tzinfo()
    scheduler = BlockingScheduler(timezone=tz)
    trigger = CronTrigger(hour=hour, minute=minute, timezone=tz)
    scheduler.add_job(_job_wrapper, trigger=trigger, name="daily-spotify-digest")
    print(f"Scheduler started; will run daily at {settings.SCHEDULE_TIME} {settings.TIMEZONE}")
    scheduler.start()
