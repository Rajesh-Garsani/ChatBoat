import asyncio

from celery import shared_task

from app.core.database import SessionLocal
from sqlalchemy import select

from app.models import CrawlJob, JobStatus
from app.services.heartbeat import touch_worker
from app.services.frontier import release_expired_leases


@shared_task(name="app.tasks.maintenance_tasks.recover_expired_leases")
def recover_expired_leases() -> int:
    async def execute() -> int:
        async with SessionLocal() as session:
            count = await release_expired_leases(session)
            await session.commit()
            return count
    return asyncio.run(execute())


@shared_task(name="app.tasks.maintenance_tasks.update_worker_heartbeat")
def update_worker_heartbeat() -> None:
    async def execute() -> None:
        async with SessionLocal() as session:
            await touch_worker(session, ["maintenance"])
            await session.commit()
    asyncio.run(execute())


@shared_task(name="app.tasks.maintenance_tasks.refresh_active_sitemaps")
def refresh_active_sitemaps() -> int:
    from app.tasks.crawl_tasks import refresh_sitemaps

    async def collect() -> list[str]:
        async with SessionLocal() as session:
            jobs = (await session.scalars(select(CrawlJob.id).where(CrawlJob.status == JobStatus.running))).all()
            return [str(job_id) for job_id in jobs]
    job_ids = asyncio.run(collect())
    for job_id in job_ids:
        refresh_sitemaps.delay(job_id)
    return len(job_ids)
