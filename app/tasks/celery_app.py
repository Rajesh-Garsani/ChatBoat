from celery import Celery
from celery.signals import worker_ready

from app.core.config import settings

celery = Celery("atlas_crawler", broker=settings.celery_broker_url, backend=settings.celery_result_backend, include=["app.tasks.crawl_tasks", "app.tasks.maintenance_tasks"])
celery.conf.update(
    task_serializer="json", result_serializer="json", accept_content=["json"], timezone="UTC", enable_utc=True,
    task_acks_late=True, task_reject_on_worker_lost=True, worker_prefetch_multiplier=1,
    broker_connection_retry_on_startup=True, task_default_queue="crawl",
    task_routes={"app.tasks.maintenance_tasks.*": {"queue": "maintenance"}},
    beat_schedule={
        "recover-expired-frontier-leases": {"task": "app.tasks.maintenance_tasks.recover_expired_leases", "schedule": 60.0},
        "heartbeat-workers": {"task": "app.tasks.maintenance_tasks.update_worker_heartbeat", "schedule": 30.0},
        "refresh-running-sitemaps": {"task": "app.tasks.maintenance_tasks.refresh_active_sitemaps", "schedule": 86400.0},
    },
)


@worker_ready.connect
def register_ready_worker(**_: object) -> None:
    update = celery.signature("app.tasks.maintenance_tasks.update_worker_heartbeat")
    update.apply_async(queue="maintenance")
