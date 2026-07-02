# AtlasCrawler System Architecture

## Objectives
AtlasCrawler is a horizontally scalable, policy-respecting web crawling and search indexing platform. PostgreSQL is the durable source of truth; Redis coordinates low-latency locks and caching; Celery assigns crawl work; OpenSearch serves retrieval; Prometheus and Grafana expose operational health.

## Component diagram
```mermaid
flowchart LR
  User[Admin / Search Client] --> API[FastAPI API + Dashboard]
  API --> PG[(PostgreSQL)]
  API --> Redis[(Redis)]
  API --> OS[(OpenSearch)]
  API --> Broker[Celery Broker / Redis or RabbitMQ]
  Broker --> W1[Celery Crawler Worker]
  Broker --> W2[Celery Crawler Worker]
  W1 --> Web[(Allowed Websites)]
  W2 --> Web
  W1 --> PG
  W2 --> PG
  W1 --> OS
  W2 --> OS
  W1 --> Redis
  W2 --> Redis
  API --> Prom[Prometheus]
  Prom --> Graf[Grafana]
```

## Crawl lifecycle
1. An administrator creates a `CrawlPolicy` and `CrawlJob` through the authenticated API.
2. `start_crawl` records seed URLs in `frontier_urls`; `(job_id, url_hash)` prevents duplicate crawl tasks.
3. Workers claim pending URLs using row locking with `SKIP LOCKED`, so multiple workers do not process one frontier row concurrently.
4. Before requests, a worker applies allow/block rules, checks robots.txt, and acquires a Redis domain time slot to enforce crawl-delay/rate limits across workers.
5. HTML is fetched asynchronously; selected jobs render JavaScript with Playwright.
6. Extracted metadata, links, JSON-LD, raw HTML, and clean text are persisted. Allowed discovered URLs return to the frontier.
7. Search documents are indexed in OpenSearch. Failed items use exponential retry timing and expired worker leases are recovered by maintenance tasks.

## Fault tolerance
- Durable frontier and events remain in PostgreSQL during worker restarts.
- `task_acks_late` plus `task_reject_on_worker_lost` returns lost Celery work to the queue.
- Expired leased frontier records are reset by scheduled maintenance.
- Individual URL attempts stop after configured maximum retries; final failures are retained for audit/reprocessing.
- OpenSearch remains rebuildable from PostgreSQL page documents.

## Capacity planning
The target of 10,000 pages/hour is a deployment objective, not an unverified guarantee. It requires testing against permitted target sites and depends on robots delays, response latency, rendering percentage, worker CPU/RAM, database IOPS, and OpenSearch shard strategy. Begin with non-rendered HTTP crawling, measure throughput, then scale workers conservatively while honoring each domain’s policy.
