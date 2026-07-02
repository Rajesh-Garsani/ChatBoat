from uuid import UUID

from fastapi import APIRouter, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import CurrentUser, DB
from app.models import PageDocument
from app.schemas.search import DocumentRead
from app.services.indexer import search_documents

router = APIRouter(prefix="/search", tags=["Search"])


@router.get("")
async def search(_: CurrentUser, q: str = Query(min_length=1, max_length=500), domain: str | None = None, job_id: UUID | None = None, page: int = Query(1, ge=1), size: int = Query(20, ge=1, le=100)) -> dict:
    response = await search_documents(q, domain, str(job_id) if job_id else None, page, size)
    hits = response.get("hits", {})
    return {"total": hits.get("total", {}).get("value", 0), "results": [{"score": hit.get("_score"), **hit.get("_source", {}), "highlights": hit.get("highlight", {})} for hit in hits.get("hits", [])], "facets": response.get("aggregations", {}), "suggestions": response.get("suggest", {})}


@router.get("/documents/{document_id}", response_model=DocumentRead)
async def get_document(document_id: UUID, db: DB, _: CurrentUser) -> PageDocument:
    document = await db.get(PageDocument, document_id)
    if not document:
        raise HTTPException(404, "Document not found")
    return document
