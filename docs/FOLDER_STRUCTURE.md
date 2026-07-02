# Folder Structure

```text
.
├── app
│   ├── api                  # REST dependencies, router and endpoint modules
│   ├── core                 # Settings, DB/Redis, auth, metrics, tracing and logging
│   ├── dashboard            # Administrator web UI assets/templates
│   ├── models               # SQLAlchemy persistence entities
│   ├── schemas              # Pydantic request/response contracts
│   ├── services             # Frontier, fetching, policies, extraction, search and resilience
│   ├── tasks                # Celery crawl and maintenance workers
│   └── main.py              # FastAPI application entrypoint
├── alembic                 # Migration environment and initial migration
├── docs                    # Architecture, ERD, API and operations guidance
├── k8s                     # Kubernetes API/worker/HPA starter manifests
├── loadtests               # Locust API performance workload
├── monitoring              # Prometheus and provisioned Grafana dashboard
├── scripts                 # Administrator bootstrap utility
├── tests                   # Unit and integration tests
├── .github/workflows       # CI quality gate and dependency-backed tests
├── docker-compose.yml      # Local/VM stack deployment
├── Dockerfile              # Shared API/worker Playwright-capable image
├── pyproject.toml          # Dependencies and quality configuration
└── README.md               # Installation and operation entrypoint
```
