# Database Design and ER Diagram

```mermaid
erDiagram
  USERS { uuid id PK string email string password_hash bool is_admin datetime created_at }
  CRAWL_POLICIES { uuid id PK string name json allowed_domains int max_depth int max_pages int concurrency float domain_delay_seconds bool respect_robots bool render_javascript }
  CRAWL_JOBS { uuid id PK uuid policy_id FK json seed_urls enum status int pages_discovered int pages_crawled int pages_indexed }
  FRONTIER_URLS { uuid id PK uuid job_id FK text canonical_url string url_hash string domain int depth enum status int attempt_count datetime next_attempt_at }
  PAGE_DOCUMENTS { uuid id PK uuid job_id FK uuid frontier_url_id FK text canonical_url string domain text title text text_content json structured_data datetime crawled_at }
  CRAWL_EVENTS { bigint id PK uuid job_id FK string level string event_type text message datetime created_at }
  WORKER_HEARTBEATS { string worker_name PK json queues int active_tasks string status datetime last_seen_at }
  CRAWL_POLICIES ||--o{ CRAWL_JOBS : governs
  CRAWL_JOBS ||--o{ FRONTIER_URLS : schedules
  CRAWL_JOBS ||--o{ PAGE_DOCUMENTS : produces
  FRONTIER_URLS ||--o| PAGE_DOCUMENTS : becomes
  CRAWL_JOBS ||--o{ CRAWL_EVENTS : emits
```

## Index strategy
- `frontier_urls(job_id, url_hash)` unique: job-scoped deduplication.
- `frontier_urls(job_id, status, priority, next_attempt_at)`: fast work claiming.
- `crawl_jobs(status)`: dashboard and scheduler filters.
- `page_documents(job_id)` and `page_documents(domain)`: document administration/filtering.
- OpenSearch mappings provide full-text fields for title, description and content; keyword fields support domain/job facets.
