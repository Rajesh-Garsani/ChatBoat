from fastapi import APIRouter, Depends

from app.api.deps import rate_limited
from app.api.routes import auth, crawls, monitoring, policies, search

api_router = APIRouter(prefix="/api/v1", dependencies=[Depends(rate_limited)])
api_router.include_router(auth.router)
api_router.include_router(policies.router)
api_router.include_router(crawls.router)
api_router.include_router(search.router)
api_router.include_router(monitoring.router)
