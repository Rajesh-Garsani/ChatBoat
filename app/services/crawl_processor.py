from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import PolicyDenied, RobotsDenied
from app.core.metrics import CRAWL_DURATION, CRAWL_ERRORS, CRAWL_REQUESTS, PAGES_INDEXED
from app.services.circuit_breaker import circuit_is_open, record_failure, record_success
from app.models import CrawlJob, CrawlPolicy, FrontierStatus, FrontierURL, JobStatus, PageDocument
from app.services.events import record_event
from app.services.extractor import extract_html
from app.services.fetcher import fetch_page
from app.services.frontier import enqueue_url, retry_url
from app.services.indexer import index_document
from app.services.policy import enforce_policy
from app.services.renderer import render_page
from app.services.robots import check_robots, wait_for_domain_slot


async def process_frontier_item(session: AsyncSession, item: FrontierURL) -> bool:
    job = await session.get(CrawlJob, item.job_id)
    if not job or job.status != JobStatus.running:
        item.status = FrontierStatus.skipped
        return False
    policy = (await session.execute(select(CrawlPolicy).where(CrawlPolicy.id == job.policy_id))).scalar_one()
    try:
        enforce_policy(item.canonical_url, item.depth, policy)
        if await circuit_is_open(item.domain):
            raise RuntimeError("Domain circuit breaker is temporarily open")
        crawl_delay = await check_robots(item.canonical_url, policy.respect_robots)
        delay = max(policy.domain_delay_seconds, crawl_delay or 0)
        await wait_for_domain_slot(item.domain, delay)
        with CRAWL_DURATION.labels(item.domain).time():
            result = await fetch_page(item.canonical_url)
        CRAWL_REQUESTS.labels(item.domain, str(result.status_code)).inc()
        if result.status_code >= 500:
            await record_failure(item.domain)
            raise RuntimeError(f"Upstream returned {result.status_code}")
        await record_success(item.domain)
        if result.content_type not in policy.allowed_content_types:
            item.status = FrontierStatus.skipped
            await record_event(session, "info", "content_skipped", "Content type not allowed", job.id, {"url": item.url, "content_type": result.content_type})
            return False
        html = await render_page(result.url) if policy.render_javascript else result.content
        extracted = extract_html(html, result.url)
        document = PageDocument(
            job_id=job.id, frontier_url_id=item.id, url=item.url, canonical_url=item.canonical_url, domain=item.domain,
            title=extracted.title, meta_description=extracted.meta_description, headings=extracted.headings, paragraphs=extracted.paragraphs,
            keywords=extracted.keywords, tags=extracted.tags, categories=extracted.categories, metadata_json=extracted.metadata, images=extracted.images, links=extracted.links, structured_data=extracted.structured_data,
            text_content=extracted.text_content, raw_html=html, status_code=result.status_code,
            content_type=result.content_type, response_time_ms=result.response_time_ms,
            content_length=result.content_length, rendered=policy.render_javascript,
        )
        session.add(document)
        await session.flush()
        await index_document({
            "id": str(document.id), "job_id": str(job.id), "url": document.url, "canonical_url": document.canonical_url,
            "domain": document.domain, "title": document.title, "meta_description": document.meta_description,
            "text_content": document.text_content, "headings": document.headings, "paragraphs": document.paragraphs, "keywords": document.keywords, "tags": document.tags, "categories": document.categories, "metadata": document.metadata_json, "structured_data": document.structured_data,
            "status_code": document.status_code, "content_type": document.content_type, "response_time_ms": document.response_time_ms,
            "rendered": document.rendered, "crawled_at": document.crawled_at.isoformat(),
        })
        document.indexed_at = datetime.now(UTC)
        item.status = FrontierStatus.crawled
        job.pages_crawled += 1
        job.pages_indexed += 1
        PAGES_INDEXED.inc()
        discovered = job.pages_discovered
        if discovered < policy.max_pages:
            for link in extracted.links:
                if discovered >= policy.max_pages:
                    break
                try:
                    enforce_policy(link, item.depth + 1, policy)
                    inserted = await enqueue_url(session, job.id, link, item.depth + 1, discovered_from=item.canonical_url)
                    discovered += int(inserted)
                except PolicyDenied:
                    continue
        await record_event(session, "info", "page_crawled", "Page fetched and indexed", job.id, {"url": item.url, "links": len(extracted.links)})
        return True
    except (RobotsDenied, PolicyDenied) as exc:
        item.status = FrontierStatus.skipped
        await record_event(session, "info", "page_skipped", str(exc), job.id, {"url": item.url})
        return False
    except Exception as exc:
        await record_failure(item.domain)
        CRAWL_ERRORS.labels(type(exc).__name__).inc()
        await retry_url(item, str(exc))
        if item.status == FrontierStatus.failed:
            job.pages_failed += 1
        await record_event(session, "error", "crawl_error", str(exc), job.id, {"url": item.url, "attempt": item.attempt_count})
        return False
