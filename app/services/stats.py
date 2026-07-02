from datetime import UTC, datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import CrawlJob, FrontierStatus, FrontierURL, JobStatus, PageDocument, WorkerHeartbeat


async def dashboard_stats(session: AsyncSession) -> dict:
    active = await session.scalar(select(func.count()).select_from(CrawlJob).where(CrawlJob.status == JobStatus.running))
    documents = await session.scalar(select(func.count()).select_from(PageDocument))
    domains = await session.scalar(select(func.count(func.distinct(PageDocument.domain))))
    pending = await session.scalar(select(func.count()).select_from(FrontierURL).where(FrontierURL.status == FrontierStatus.pending))
    failed = await session.scalar(select(func.count()).select_from(FrontierURL).where(FrontierURL.status == FrontierStatus.failed))
    online_workers = await session.scalar(select(func.count()).select_from(WorkerHeartbeat).where(WorkerHeartbeat.last_seen_at >= datetime.now(UTC) - timedelta(minutes=2)))
    return {"active_crawls": active or 0, "pages_indexed": documents or 0, "domains_crawled": domains or 0, "queue_pending": pending or 0, "failed_urls": failed or 0, "online_workers": online_workers or 0}
