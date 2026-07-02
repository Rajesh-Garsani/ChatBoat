from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, field_validator

from app.models.entities import JobStatus


class PolicyCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    allowed_domains: list[str] = Field(default_factory=list)
    blocked_domains: list[str] = Field(default_factory=list)
    allow_patterns: list[str] = Field(default_factory=list)
    block_patterns: list[str] = Field(default_factory=list)
    allowed_content_types: list[str] = Field(default_factory=lambda: ["text/html", "application/xhtml+xml"])
    blocked_extensions: list[str] = Field(default_factory=lambda: [".zip", ".mp4", ".jpg", ".png", ".pdf"])
    max_depth: int = Field(default=3, ge=0, le=20)
    max_pages: int = Field(default=1000, ge=1, le=1_000_000)
    concurrency: int = Field(default=10, ge=1, le=200)
    domain_delay_seconds: float = Field(default=1.0, ge=0.1, le=3600)
    respect_robots: bool = True
    render_javascript: bool = False

    @field_validator("allowed_domains", "blocked_domains")
    @classmethod
    def clean_domains(cls, values: list[str]) -> list[str]:
        return sorted({v.strip().lower().lstrip(".") for v in values if v.strip()})


class PolicyRead(PolicyCreate):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    created_at: datetime


class CrawlJobCreate(BaseModel):
    name: str = Field(min_length=2, max_length=200)
    seed_urls: list[HttpUrl] = Field(min_length=1, max_length=1000)
    policy_id: UUID
    scheduled_at: datetime | None = None


class CrawlJobRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    name: str
    seed_urls: list[str]
    status: JobStatus
    policy_id: UUID
    pages_discovered: int
    pages_crawled: int
    pages_failed: int
    pages_indexed: int
    scheduled_at: datetime | None
    started_at: datetime | None
    completed_at: datetime | None
    created_at: datetime
    updated_at: datetime


class EventRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    level: str
    event_type: str
    message: str
    data: dict
    created_at: datetime
