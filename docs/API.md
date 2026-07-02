# API Guide

The live OpenAPI UI is available at `/docs`; ReDoc is available at `/redoc`.

## Authentication
`POST /api/v1/auth/token` with JSON body `{ "email": "admin@example.com", "password": "..." }` returns a bearer token. Send `Authorization: Bearer <token>` for protected operations.

## Policies
- `POST /api/v1/policies`: create allow/block, depth, pacing, robots and rendering rules.
- `GET /api/v1/policies`: list configured policies.

## Crawl management
- `POST /api/v1/crawls`: create and start or schedule a crawl job.
- `GET /api/v1/crawls`: recent crawl jobs.
- `GET /api/v1/crawls/{job_id}`: job state and counters.
- `POST /api/v1/crawls/{job_id}/pause|resume|stop`: operational controls.
- `GET /api/v1/crawls/{job_id}/events`: audit/event log.

Example crawl request:
```json
{
  "name": "Documentation Crawl",
  "seed_urls": ["https://example.org/docs/"],
  "policy_id": "POLICY_UUID"
}
```

## Search and document retrieval
- `GET /api/v1/search?q=database&domain=example.org&page=1&size=20`: full-text search with domain/job filters, relevance scores, highlighted fragments, domain facets and term suggestions.
- `GET /api/v1/search/documents/{document_id}`: persisted extracted document.

## Monitoring
- `GET /api/v1/monitoring/stats`: page/domain/job/worker summary.
- `GET /api/v1/monitoring/queue`: frontier counts by state.
- `GET /api/v1/monitoring/workers`: worker heartbeat state.
- `GET /metrics`: Prometheus metrics.
- `GET /health/live` and `GET /health/ready`: orchestration probes.
