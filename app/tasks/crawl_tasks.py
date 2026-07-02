import asyncio
from datetime import UTC, datetime
from uuid import UUID

from celery import shared_task
from sqlalchemy import func, select

from app.core.database import SessionLocal
from app.models import CrawlJob, CrawlPolicy, FrontierStatus, FrontierURL, JobStatus
from app.services.crawl_processor import process_frontier_item
from app.services.frontier import claim_url, enqueue_url
from app.services.heartbeat import touch_worker


async def _start_job(job_id: UUID) -> int:
    async with SessionLocal() as session:
        job = await session.get(CrawlJob, job_id)
        if not job or job.status not in {JobStatus.pending, JobStatus.paused, JobStatus.running}:
            return 0
        job.status = JobStatus.running
        job.started_at = job.started_at or datetime.now(UTC)
        for url in job.seed_urls:
            await enqueue_url(session, job.id, url, depth=0, priority=1000)
        await session.commit()
        policy = await session.get(CrawlPolicy, job.policy_id)
        return policy.concurrency if policy else 10


@shared_task(name="app.tasks.crawl_tasks.start_crawl")
def start_crawl(job_id: str) -> None:
    concurrency = asyncio.run(_start_job(UUID(job_id)))
    for _ in range(concurrency):
        crawl_next.delay(job_id)


async def _crawl_next(job_id: UUID) -> bool:
    async with SessionLocal() as session:
        await touch_worker(session, ["crawl"])
        job = await session.get(CrawlJob, job_id)
        if not job or job.status != JobStatus.running:
            return False
        item = await claim_url(session, job_id)
        if not item:
            remaining = await session.scalar(select(func.count()).select_from(FrontierURL).where(FrontierURL.job_id == job_id, FrontierURL.status.in_([FrontierStatus.pending, FrontierStatus.leased])))
            if not remaining:
                job.status = JobStatus.completed
                job.completed_at = datetime.now(UTC)
                await session.commit()
            return False
        await process_frontier_item(session, item)
        await session.commit()
        return True


@shared_task(bind=True, name="app.tasks.crawl_tasks.crawl_next", autoretry_for=(ConnectionError,), retry_backoff=True, retry_jitter=True, max_retries=5)
def crawl_next(self, job_id: str) -> None:
    processed = asyncio.run(_crawl_next(UUID(job_id)))
    if processed:
        crawl_next.delay(job_id)

async def _refresh_sitemaps(job_id: UUID) -> int:
    from app.models import CrawlPolicy
    from app.services.policy import enforce_policy
    from app.services.robots import get_robots_text
    from app.services.sitemap import discover_sitemaps, parse_sitemap

    count = 0
    async with SessionLocal() as session:
        job = await session.get(CrawlJob, job_id)
        if not job:
            return 0
        policy = await session.get(CrawlPolicy, job.policy_id)
        pending_sitemaps: list[str] = []
        for seed in job.seed_urls:
            pending_sitemaps.extend(await discover_sitemaps(await get_robots_text(seed)))
        visited: set[str] = set()
        while pending_sitemaps and len(visited) < 100:
            sitemap_url = pending_sitemaps.pop()
            if sitemap_url in visited:
                continue
            visited.add(sitemap_url)
            try:
                enforce_policy(sitemap_url, 0, policy)
            except Exception:
                continue
            urls, nested = await parse_sitemap(sitemap_url)
            pending_sitemaps.extend(nested)
            for url in urls:
                try:
                    enforce_policy(url, 0, policy)
                    count += int(await enqueue_url(session, job.id, url, depth=0, priority=500, discovered_from=sitemap_url))
                except Exception:
                    continue
        await session.commit()
    return count


@shared_task(name="app.tasks.crawl_tasks.refresh_sitemaps")
def refresh_sitemaps(job_id: str) -> int:
    return asyncio.run(_refresh_sitemaps(UUID(job_id)))
