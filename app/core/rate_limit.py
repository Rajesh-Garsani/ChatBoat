import time

from fastapi import HTTPException, Request, status

from app.core.config import settings
from app.core.redis import redis_client


async def enforce_api_rate_limit(request: Request) -> None:
    client = request.client.host if request.client else "unknown"
    window = int(time.time() // 60)
    key = f"api:rate:{client}:{window}"
    count = await redis_client.incr(key)
    if count == 1:
        await redis_client.expire(key, 65)
    if count > settings.api_rate_limit_per_minute:
        raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail="Rate limit exceeded")
