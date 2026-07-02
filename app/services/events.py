from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.models import CrawlEvent


async def record_event(session: AsyncSession, level: str, event_type: str, message: str, job_id: UUID | None = None, data: dict | None = None) -> None:
    session.add(CrawlEvent(job_id=job_id, level=level, event_type=event_type, message=message, data=data or {}))
