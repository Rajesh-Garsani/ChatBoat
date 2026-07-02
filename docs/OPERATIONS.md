# Deployment, Security, Scaling and Monitoring Guide

## Production security checklist
- Replace all example secrets and use a secret manager; never deploy the example admin password.
- Terminate TLS at a trusted ingress/reverse proxy and restrict dashboard/API origins.
- Run PostgreSQL, Redis and OpenSearch on private networks with authentication, encryption, backups and least privilege.
- Set a truthful crawler `User-Agent` with a public policy/contact page.
- Configure explicit allowed domains for every crawl; keep robots compliance enabled unless crawling your own controlled environment.
- Treat raw HTML as untrusted data; do not render it directly in an administrative browser.
- Enforce retention limits for raw content and crawl logs according to legal/privacy requirements.

## Scaling
- Scale Celery workers first for static HTML workloads; dedicate separate worker queues for Playwright rendering because browser pages are memory-heavy.
- Increase concurrency only after observing domain pacing, memory, errors, PostgreSQL lock contention and OpenSearch indexing latency.
- For production OpenSearch, increase replicas and tune shards based on measured index volume; Docker Compose intentionally uses a single-node local configuration.
- RabbitMQ can replace Redis as the Celery broker: start the optional service with `docker compose --profile rabbitmq up -d rabbitmq` and set `CELERY_BROKER_URL=amqp://crawler:crawler@rabbitmq:5672//`. Redis remains useful for robots caching and domain-slot coordination.

## Monitoring and alerts
Recommended alert conditions: sustained HTTP error increase, growing pending frontier, no online worker heartbeat, OpenSearch failures, API p95 latency increase, PostgreSQL/Redis health failures, and disk usage nearing limits. Grafana is provisioned with an overview dashboard and Flower provides task inspection.

## Reindex strategy
PostgreSQL stores processed pages so an operator can add a maintenance task to stream stored documents into a new OpenSearch index, validate it, then change `OPENSEARCH_INDEX` or an alias.
