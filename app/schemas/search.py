from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class SearchQuery(BaseModel):
    q: str = Field(min_length=1, max_length=500)
    domain: str | None = None
    job_id: UUID | None = None
    page: int = Field(default=1, ge=1)
    size: int = Field(default=20, ge=1, le=100)


class DocumentRead(BaseModel):
    id: UUID
    job_id: UUID
    url: str
    canonical_url: str
    domain: str
    title: str | None
    meta_description: str | None
    text_content: str | None
    headings: list
    paragraphs: list
    keywords: list
    tags: list
    categories: list
    metadata_json: dict
    structured_data: list
    status_code: int | None
    crawled_at: datetime
