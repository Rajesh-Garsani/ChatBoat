from functools import lru_cache
from typing import Literal

from pydantic import EmailStr, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", case_sensitive=False, extra="ignore")

    app_name: str = "AtlasCrawler"
    environment: Literal["development", "testing", "production"] = "development"
    debug: bool = False
    secret_key: str = Field(min_length=32)
    access_token_expire_minutes: int = 60
    admin_email: EmailStr = "admin@example.com"
    admin_password: str = "ChangeMeNow123!"
    api_rate_limit_per_minute: int = 120

    database_url: str = "postgresql+asyncpg://crawler:crawler@postgres:5432/crawler"
    redis_url: str = "redis://redis:6379/0"
    celery_broker_url: str = "redis://redis:6379/1"
    celery_result_backend: str = "redis://redis:6379/2"

    opensearch_host: str = "opensearch"
    opensearch_port: int = 9200
    opensearch_user: str = "admin"
    opensearch_password: str = "admin"
    opensearch_use_ssl: bool = False
    opensearch_verify_certs: bool = False
    opensearch_index: str = "web_pages_v1"

    crawler_user_agent: str = "AtlasCrawlerBot/1.0 (+https://example.com/crawler-policy)"
    default_concurrency: int = 20
    max_concurrency: int = 200
    default_domain_delay_seconds: float = 1.0
    max_crawl_pages: int = 100000
    request_timeout_seconds: float = 20.0
    max_response_bytes: int = 5_242_880
    playwright_enabled: bool = True
    playwright_timeout_ms: int = 30_000
    log_level: str = "INFO"
    otel_exporter_otlp_endpoint: str | None = None


@lru_cache

def get_settings() -> Settings:
    return Settings()


settings = get_settings()
