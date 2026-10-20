"""
Configurare APScheduler — alternativă simplă la Celery Beat pentru joburi programate.
Pentru scalare mai mare (multi-worker, retry avansat, task queue pentru procesarea
grea a PDF-urilor), înlocuiește cu Celery + Redis păstrând aceleași funcții din tasks/.
"""
from apscheduler.schedulers.asyncio import AsyncIOScheduler

from config import settings
from tasks.cron import verifica_facturi_scadente, verifica_runway_risc

scheduler = AsyncIOScheduler()


def start_scheduler() -> None:
    scheduler.add_job(
        verifica_facturi_scadente,
        "interval",
        minutes=settings.cron_interval_minute,
        id="verifica_facturi_scadente",
        replace_existing=True,
    )
    scheduler.add_job(
        verifica_runway_risc,
        "interval",
        minutes=settings.cron_interval_minute,
        id="verifica_runway_risc",
        replace_existing=True,
    )
    scheduler.start()
