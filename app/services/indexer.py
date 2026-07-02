import asyncio
from typing import Any

from opensearchpy import OpenSearch

from app.core.config import settings

MAPPING: dict[str, Any] = {
    "settings": {"number_of_shards": 2, "number_of_replicas": 0, "analysis": {"analyzer": {"content_analyzer": {"type": "standard"}}}},
    "mappings": {
        "properties": {
            "id": {"type": "keyword"}, "job_id": {"type": "keyword"}, "url": {"type": "keyword", "ignore_above": 4096},
            "canonical_url": {"type": "keyword", "ignore_above": 4096}, "domain": {"type": "keyword"},
            "title": {"type": "text", "analyzer": "content_analyzer", "fields": {"keyword": {"type": "keyword", "ignore_above": 256}}},
            "meta_description": {"type": "text", "analyzer": "content_analyzer"}, "text_content": {"type": "text", "analyzer": "content_analyzer"},
            "headings": {"type": "object"}, "paragraphs": {"type": "text"}, "keywords": {"type": "keyword"}, "tags": {"type": "keyword"}, "categories": {"type": "keyword"}, "metadata": {"type": "object", "enabled": False}, "structured_data": {"type": "object", "enabled": False},
            "status_code": {"type": "integer"}, "content_type": {"type": "keyword"}, "crawled_at": {"type": "date"},
            "response_time_ms": {"type": "integer"}, "rendered": {"type": "boolean"}
        }
    },
}


def client() -> OpenSearch:
    return OpenSearch(
        hosts=[{"host": settings.opensearch_host, "port": settings.opensearch_port}],
        http_auth=(settings.opensearch_user, settings.opensearch_password),
        use_ssl=settings.opensearch_use_ssl,
        verify_certs=settings.opensearch_verify_certs,
        ssl_assert_hostname=False,
        ssl_show_warn=False,
    )


async def ensure_index() -> None:
    os_client = client()
    exists = await asyncio.to_thread(os_client.indices.exists, index=settings.opensearch_index)
    if not exists:
        await asyncio.to_thread(os_client.indices.create, index=settings.opensearch_index, body=MAPPING)


async def index_document(document: dict[str, Any]) -> None:
    os_client = client()
    await asyncio.to_thread(os_client.index, index=settings.opensearch_index, id=document["id"], body=document, refresh=False)


async def search_documents(q: str, domain: str | None, job_id: str | None, page: int, size: int) -> dict[str, Any]:
    filters: list[dict[str, Any]] = []
    if domain:
        filters.append({"term": {"domain": domain.lower()}})
    if job_id:
        filters.append({"term": {"job_id": job_id}})
    body = {
        "from": (page - 1) * size, "size": size,
        "query": {"bool": {"must": [{"multi_match": {"query": q, "fields": ["title^4", "headings.text^2", "keywords^3", "tags^2", "categories^2", "meta_description^2", "text_content"], "type": "best_fields"}}], "filter": filters}},
        "highlight": {"fields": {"text_content": {"fragment_size": 160, "number_of_fragments": 2}}},
        "aggs": {"domains": {"terms": {"field": "domain", "size": 20}}},
        "suggest": {"title_suggest": {"text": q, "term": {"field": "title"}}},
    }
    os_client = client()
    return await asyncio.to_thread(os_client.search, index=settings.opensearch_index, body=body)
