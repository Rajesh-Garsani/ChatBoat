import asyncio
from urllib.parse import urlparse
from urllib.robotparser import RobotFileParser

import httpx

from app.core.config import settings
from app.core.exceptions import RobotsDenied
from app.core.redis import redis_client

CACHE_TTL_SECONDS = 3600


async def _download_robots(base_url: str) -> str:
    robots_url = f"{base_url}/robots.txt"
    async with httpx.AsyncClient(timeout=settings.request_timeout_seconds, follow_redirects=True, headers={"User-Agent": settings.crawler_user_agent}) as client:
        response = await client.get(robots_url)
        return response.text if response.status_code == 200 else ""


async def get_robots_text(url: str) -> str:
    parsed = urlparse(url)
    base = f"{parsed.scheme}://{parsed.netloc}"
    key = f"robots:{base}"
    cached = await redis_client.get(key)
    if cached is not None:
        return cached
    text = await _download_robots(base)
    await redis_client.setex(key, CACHE_TTL_SECONDS, text)
    return text


async def check_robots(url: str, enabled: bool = True) -> float | None:
    if not enabled:
        return None
    text = await get_robots_text(url)
    parser = RobotFileParser()
    parser.set_url(url)
    parser.parse(text.splitlines())
    if not parser.can_fetch(settings.crawler_user_agent, url):
        raise RobotsDenied("robots.txt disallows crawling this URL")
    delay = parser.crawl_delay(settings.crawler_user_agent) or parser.crawl_delay("*")
    return float(delay) if delay is not None else None


async def wait_for_domain_slot(domain: str, delay_seconds: float) -> None:
    key = f"crawl:domain-slot:{domain}"
    milliseconds = max(100, int(delay_seconds * 1000))
    while not await redis_client.set(key, "1", nx=True, px=milliseconds):
        await asyncio.sleep(min(delay_seconds, 0.5))
