from datetime import UTC, datetime, timedelta
from uuid import UUID

from sqlalchemy import func, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import CrawlJob, FrontierStatus, FrontierURL
from app.services.url_utils import canonicalize_url, domain_for, url_hash


async def enqueue_url(session: AsyncSession, job_id: UUID, url: str, depth: int, priority: int = 100, discovered_from: str | None = None) -> bool:
    canonical = canonicalize_url(url)
    statement = insert(FrontierURL).values(
        job_id=job_id, url=url, canonical_url=canonical, url_hash=url_hash(canonical), domain=domain_for(canonical),
        depth=depth, priority=priority, discovered_from=discovered_from,
    ).on_conflict_do_nothing(constraint="uq_frontier_job_hash")
    result = await session.execute(statement)
    inserted = result.rowcount == 1
    if inserted:
        await session.execute(update(CrawlJob).where(CrawlJob.id == job_id).values(pages_discovered=CrawlJob.pages_discovered + 1))
    return inserted


async def claim_url(session: AsyncSession, job_id: UUID) -> FrontierURL | None:
    now = datetime.now(UTC)
    query = (
        select(FrontierURL)
        .where(FrontierURL.job_id == job_id, FrontierURL.status == FrontierStatus.pending, FrontierURL.next_attempt_at <= now)
        .order_by(FrontierURL.priority.desc(), FrontierURL.created_at.asc())
        .with_for_update(skip_locked=True)
        .limit(1)
    )
    item = (await session.scalars(query)).first()
    if item:
        item.status = FrontierStatus.leased
        item.leased_at = now
        item.attempt_count += 1
        await session.flush()
    return item


async def retry_url(item: FrontierURL, error: str, base_delay_seconds: int = 10) -> None:
    item.last_error = error[:2000]
    if item.attempt_count >= item.max_attempts:
        item.status = FrontierStatus.failed
    else:
        item.status = FrontierStatus.pending
        item.next_attempt_at = datetime.now(UTC) + timedelta(seconds=base_delay_seconds * (2 ** (item.attempt_count - 1)))


async def release_expired_leases(session: AsyncSession, lease_minutes: int = 10) -> int:
    cutoff = datetime.now(UTC) - timedelta(minutes=lease_minutes)
    result = await session.execute(
        update(FrontierURL)
        .where(FrontierURL.status == FrontierStatus.leased, FrontierURL.leased_at < cutoff)
        .values(status=FrontierStatus.pending, next_attempt_at=datetime.now(UTC), last_error="Recovered expired worker lease")
    )
    return result.rowcount


async def queue_counts(session: AsyncSession, job_id: UUID | None = None) -> dict[str, int]:
    query = select(FrontierURL.status, func.count()).group_by(FrontierURL.status)
    if job_id:
        query = query.where(FrontierURL.job_id == job_id)
    rows = (await session.execute(query)).all()
    return {status.value: count for status, count in rows}
