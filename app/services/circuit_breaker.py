from app.core.redis import redis_client

FAILURE_THRESHOLD = 5
OPEN_SECONDS = 60


async def circuit_is_open(domain: str) -> bool:
    return bool(await redis_client.exists(f"circuit:open:{domain}"))


async def record_failure(domain: str) -> None:
    key = f"circuit:fail:{domain}"
    failures = await redis_client.incr(key)
    await redis_client.expire(key, OPEN_SECONDS)
    if failures >= FAILURE_THRESHOLD:
        await redis_client.setex(f"circuit:open:{domain}", OPEN_SECONDS, "1")


async def record_success(domain: str) -> None:
    await redis_client.delete(f"circuit:fail:{domain}")
