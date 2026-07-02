from datetime import UTC, datetime
from uuid import UUID

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select

from app.api.deps import AdminUser, DB
from app.models import CrawlEvent, CrawlJob, CrawlPolicy, JobStatus
from app.schemas.crawls import CrawlJobCreate, CrawlJobRead, EventRead
from app.tasks.crawl_tasks import refresh_sitemaps, start_crawl

router = APIRouter(prefix="/crawls", tags=["Crawl Management"])


@router.post("", response_model=CrawlJobRead, status_code=status.HTTP_201_CREATED)
async def create_crawl(payload: CrawlJobCreate, db: DB, _: AdminUser) -> CrawlJob:
    policy = await db.get(CrawlPolicy, payload.policy_id)
    if not policy:
        raise HTTPException(404, "Crawl policy not found")
    job = CrawlJob(name=payload.name, seed_urls=[str(url) for url in payload.seed_urls], policy_id=payload.policy_id, scheduled_at=payload.scheduled_at)
    db.add(job)
    await db.commit()
    await db.refresh(job)
    if not payload.scheduled_at or payload.scheduled_at <= datetime.now(UTC):
        start_crawl.delay(str(job.id))
    else:
        start_crawl.apply_async(args=[str(job.id)], eta=payload.scheduled_at)
    return job


@router.get("", response_model=list[CrawlJobRead])
async def list_crawls(db: DB, _: AdminUser) -> list[CrawlJob]:
    return list((await db.scalars(select(CrawlJob).order_by(CrawlJob.created_at.desc()).limit(100))).all())


@router.get("/{job_id}", response_model=CrawlJobRead)
async def get_crawl(job_id: UUID, db: DB, _: AdminUser) -> CrawlJob:
    job = await db.get(CrawlJob, job_id)
    if not job:
        raise HTTPException(404, "Crawl job not found")
    return job


async def change_status(job_id: UUID, db: DB, allowed: set[JobStatus], target: JobStatus) -> CrawlJob:
    job = await db.get(CrawlJob, job_id)
    if not job:
        raise HTTPException(404, "Crawl job not found")
    if job.status not in allowed:
        raise HTTPException(409, f"Cannot change {job.status.value} job to {target.value}")
    job.status = target
    if target == JobStatus.running:
        start_crawl.delay(str(job.id))
    elif target == JobStatus.stopped:
        job.completed_at = datetime.now(UTC)
    await db.commit()
    await db.refresh(job)
    return job


@router.post("/{job_id}/start", response_model=CrawlJobRead)
async def start_existing_crawl(job_id: UUID, db: DB, _: AdminUser) -> CrawlJob:
    return await change_status(job_id, db, {JobStatus.pending}, JobStatus.running)


@router.post("/{job_id}/pause", response_model=CrawlJobRead)
async def pause_crawl(job_id: UUID, db: DB, _: AdminUser) -> CrawlJob:
    return await change_status(job_id, db, {JobStatus.running}, JobStatus.paused)


@router.post("/{job_id}/resume", response_model=CrawlJobRead)
async def resume_crawl(job_id: UUID, db: DB, _: AdminUser) -> CrawlJob:
    return await change_status(job_id, db, {JobStatus.paused}, JobStatus.running)


@router.post("/{job_id}/stop", response_model=CrawlJobRead)
async def stop_crawl(job_id: UUID, db: DB, _: AdminUser) -> CrawlJob:
    return await change_status(job_id, db, {JobStatus.pending, JobStatus.running, JobStatus.paused}, JobStatus.stopped)


@router.get("/{job_id}/events", response_model=list[EventRead])
async def crawl_events(job_id: UUID, db: DB, _: AdminUser) -> list[CrawlEvent]:
    return list((await db.scalars(select(CrawlEvent).where(CrawlEvent.job_id == job_id).order_by(CrawlEvent.created_at.desc()).limit(200))).all())


@router.post("/{job_id}/sitemaps/refresh")
async def refresh_job_sitemaps(job_id: UUID, db: DB, _: AdminUser) -> dict:
    if not await db.get(CrawlJob, job_id):
        raise HTTPException(404, "Crawl job not found")
    refresh_sitemaps.delay(str(job_id))
    return {"message": "Sitemap refresh queued", "job_id": str(job_id)}
