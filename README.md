# AtlasCrawler — Distributed Web Crawler and Search Indexing Platform

AtlasCrawler is a production-shaped Python 3.12 platform for compliant, distributed crawling, extraction, storage and full-text search. It provides FastAPI REST APIs and an admin dashboard, Celery workers, PostgreSQL durable URL frontier, Redis rate coordination/cache, OpenSearch indexing, Playwright rendering, Prometheus/Grafana monitoring, Docker Compose deployment, Kubernetes templates, migrations and tests.

## Responsible crawling defaults
The platform is designed for websites you own or are permitted to crawl. It validates HTTP(S) URLs, supports allow/block lists, enforces depth and content rules, reads `robots.txt`, uses crawl-delay where declared, allows a transparent user agent, and coordinates per-domain pacing across workers.

## Included modules
- URL frontier: deduplication, priorities, leasing, retry timing, failure retention and lease recovery.
- Crawl processing: async fetch, configurable policy rules, robots handling, sitemap parser, HTML/JSON-LD extraction and optional JavaScript rendering.
- Search: OpenSearch mapping, indexing, full-text relevance, filters, highlighting, facets and suggestions.
- Operations: JWT admin authentication, dashboard, structured events, metrics, health checks, Docker Compose, Grafana provisioning, Flower and Kubernetes examples.

## Run locally with Docker
1. Copy the configuration: `cp .env.example .env` and replace `SECRET_KEY`, `ADMIN_EMAIL`, `ADMIN_PASSWORD`, and OpenSearch/admin secrets.
2. Start services: `docker compose up --build -d`.
3. Create the first administrator: `docker compose exec api python -m scripts.create_admin`.
4. Open the dashboard at port `8000`, OpenAPI at `/docs`, Grafana at port `3000`, Prometheus at port `9090`, and Flower at port `5555`.

## First crawl
1. Sign in through the dashboard or `POST /api/v1/auth/token`.
2. Create a policy with `allowed_domains` explicitly set to the permitted target domain, `respect_robots: true`, an appropriate delay, and conservative depth/page limits.
3. Create a crawl using one or more permitted seed URLs.
4. Watch `/api/v1/monitoring/stats`, the dashboard and Grafana; use `/api/v1/search` after documents are indexed.

## Development without Docker
Use PostgreSQL, Redis and OpenSearch locally, create a Python 3.12 virtual environment, install `pip install -e ".[dev]"`, install browser support with `playwright install chromium`, set `.env`, run `alembic upgrade head`, then run the API and worker:
```bash
uvicorn app.main:app --reload
celery -A app.tasks.celery_app:celery worker --loglevel=INFO -Q crawl,maintenance
celery -A app.tasks.celery_app:celery beat --loglevel=INFO
```

## Tests and quality gates
```bash
pytest
ruff check app tests scripts
locust -f loadtests/locustfile.py --host=http://localhost:8000
```
The configuration sets a 90% coverage gate; achieving that gate should be verified in your CI environment before production deployment.

## Architecture and operations documentation
- `docs/ARCHITECTURE.md`: component design, crawl lifecycle and fault tolerance.
- `docs/ERD.md`: entity relationship diagram and database index rationale.
- `docs/API.md`: API endpoints and request examples.
- `docs/OPERATIONS.md`: security, deployment, scaling, monitoring and reindexing.
- `docs/FOLDER_STRUCTURE.md`: repository module map.

## Production validation boundary
This repository provides an implementable, containerized platform baseline. An enterprise production launch still requires your target-domain permission review, security review, secret management, TLS/private networking, backups, high-availability infrastructure, load testing against permitted workloads, operational alerts and CI evidence for the coverage/performance targets.
