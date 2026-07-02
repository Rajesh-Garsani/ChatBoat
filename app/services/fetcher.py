import time
from dataclasses import dataclass

import httpx

from app.core.config import settings
from app.core.exceptions import OversizedResponse


@dataclass
class FetchResult:
    url: str
    status_code: int
    content_type: str
    content: str
    response_time_ms: int
    content_length: int


async def fetch_page(url: str) -> FetchResult:
    timeout = httpx.Timeout(settings.request_timeout_seconds)
    limits = httpx.Limits(max_connections=settings.max_concurrency, max_keepalive_connections=settings.default_concurrency)
    started = time.perf_counter()
    async with httpx.AsyncClient(http2=True, follow_redirects=True, timeout=timeout, limits=limits, headers={"User-Agent": settings.crawler_user_agent}) as client:
        async with client.stream("GET", url) as response:
            chunks: list[bytes] = []
            total = 0
            async for chunk in response.aiter_bytes():
                total += len(chunk)
                if total > settings.max_response_bytes:
                    raise OversizedResponse("Response exceeded configured maximum size")
                chunks.append(chunk)
            elapsed = int((time.perf_counter() - started) * 1000)
            return FetchResult(
                url=str(response.url), status_code=response.status_code,
                content_type=response.headers.get("content-type", "").split(";")[0].lower(),
                content=b"".join(chunks).decode(response.encoding or "utf-8", errors="replace"),
                response_time_ms=elapsed, content_length=total,
            )
