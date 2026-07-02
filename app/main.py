from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from prometheus_fastapi_instrumentator import Instrumentator

from app.api.router import api_router
from app.core.config import settings
from app.core.database import db_healthcheck
from app.core.logging import configure_logging, log
from app.core.redis import redis_healthcheck, redis_client
from app.services.indexer import ensure_index
from app.core.tracing import configure_tracing

BASE_DIR = Path(__file__).parent
TEMPLATES = Jinja2Templates(directory=str(BASE_DIR / "dashboard" / "templates"))


@asynccontextmanager
async def lifespan(_: FastAPI):
    configure_logging()
    await ensure_index()
    log.info("application_started", application=settings.app_name, environment=settings.environment)
    yield
    await redis_client.aclose()
    log.info("application_stopped", application=settings.app_name)


app = FastAPI(title=settings.app_name, version="1.0.0", description="Distributed policy-respecting web crawler and full-text indexing platform.", lifespan=lifespan)
app.include_router(api_router)
app.mount("/static", StaticFiles(directory=str(BASE_DIR / "dashboard" / "static")), name="static")
Instrumentator().instrument(app).expose(app, include_in_schema=False)
configure_tracing(app)


@app.get("/", response_class=HTMLResponse, include_in_schema=False)
async def dashboard(request: Request) -> HTMLResponse:
    return TEMPLATES.TemplateResponse(request=request, name="index.html", context={"app_name": settings.app_name})


@app.get("/health/live", tags=["Health"])
async def live() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/health/ready", tags=["Health"])
async def ready() -> dict[str, str]:
    await db_healthcheck()
    await redis_healthcheck()
    return {"status": "ready"}
