from datetime import UTC, datetime, timedelta

from fastapi import APIRouter
from sqlalchemy import select

from app.api.deps import AdminUser, DB
from app.models import WorkerHeartbeat
from app.services.frontier import queue_counts
from app.services.stats import dashboard_stats

router = APIRouter(prefix="/monitoring", tags=["Monitoring"])


@router.get("/stats")
async def stats(db: DB, _: AdminUser) -> dict:
    return await dashboard_stats(db)


@router.get("/queue")
async def queue(db: DB, _: AdminUser) -> dict:
    return await queue_counts(db)


@router.get("/workers")
async def workers(db: DB, _: AdminUser) -> list[dict]:
    items = (await db.scalars(select(WorkerHeartbeat).order_by(WorkerHeartbeat.last_seen_at.desc()))).all()
    cutoff = datetime.now(UTC) - timedelta(minutes=2)
    return [{"worker_name": w.worker_name, "status": "online" if w.last_seen_at >= cutoff else "offline", "queues": w.queues, "last_seen_at": w.last_seen_at} for w in items]
