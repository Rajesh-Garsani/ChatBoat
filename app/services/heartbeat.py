import socket
from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.models import WorkerHeartbeat


async def touch_worker(session: AsyncSession, queues: list[str] | None = None) -> None:
    hostname = socket.gethostname()
    heartbeat = await session.get(WorkerHeartbeat, hostname)
    if heartbeat is None:
        heartbeat = WorkerHeartbeat(worker_name=hostname, queues=queues or ["crawl"])
        session.add(heartbeat)
    heartbeat.status = "online"
    heartbeat.last_seen_at = datetime.now(UTC)
