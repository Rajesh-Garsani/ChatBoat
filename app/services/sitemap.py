from xml.etree import ElementTree

import httpx

from app.core.config import settings
from app.services.url_utils import canonicalize_url

NS = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}


async def discover_sitemaps(robots_text: str) -> list[str]:
    return [line.split(":", 1)[1].strip() for line in robots_text.splitlines() if line.lower().startswith("sitemap:")]


async def parse_sitemap(url: str) -> tuple[list[str], list[str]]:
    async with httpx.AsyncClient(timeout=settings.request_timeout_seconds, headers={"User-Agent": settings.crawler_user_agent}) as client:
        response = await client.get(url)
        response.raise_for_status()
    root = ElementTree.fromstring(response.content)
    if root.tag.endswith("sitemapindex"):
        return [], [node.text.strip() for node in root.findall("sm:sitemap/sm:loc", NS) if node.text]
    urls = []
    for node in root.findall("sm:url/sm:loc", NS):
        if node.text:
            try:
                urls.append(canonicalize_url(node.text.strip()))
            except ValueError:
                pass
    return urls, []
