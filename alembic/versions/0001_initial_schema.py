"""Initial crawler platform schema."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0001_initial_schema"
down_revision = None
branch_labels = None
depends_on = None
job_status = postgresql.ENUM("pending", "running", "paused", "stopped", "completed", "failed", name="jobstatus", create_type=False)
frontier_status = postgresql.ENUM("pending", "leased", "crawled", "failed", "skipped", name="frontierstatus", create_type=False)


def upgrade() -> None:
    job_status.create(op.get_bind(), checkfirst=True)
    frontier_status.create(op.get_bind(), checkfirst=True)
    op.create_table("users", sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True), sa.Column("email", sa.String(320), nullable=False), sa.Column("password_hash", sa.String(255), nullable=False), sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()), sa.Column("is_admin", sa.Boolean(), nullable=False, server_default=sa.false()), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False))
    op.create_index("ix_users_email", "users", ["email"], unique=True)
    op.create_table("crawl_policies", sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True), sa.Column("name", sa.String(120), nullable=False, unique=True), sa.Column("allowed_domains", sa.JSON(), nullable=False), sa.Column("blocked_domains", sa.JSON(), nullable=False), sa.Column("allow_patterns", sa.JSON(), nullable=False), sa.Column("block_patterns", sa.JSON(), nullable=False), sa.Column("allowed_content_types", sa.JSON(), nullable=False), sa.Column("blocked_extensions", sa.JSON(), nullable=False), sa.Column("max_depth", sa.Integer(), nullable=False), sa.Column("max_pages", sa.Integer(), nullable=False), sa.Column("concurrency", sa.Integer(), nullable=False), sa.Column("domain_delay_seconds", sa.Float(), nullable=False), sa.Column("respect_robots", sa.Boolean(), nullable=False), sa.Column("render_javascript", sa.Boolean(), nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False))
    op.create_table("crawl_jobs", sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True), sa.Column("name", sa.String(200), nullable=False), sa.Column("seed_urls", sa.JSON(), nullable=False), sa.Column("status", job_status, nullable=False), sa.Column("policy_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("crawl_policies.id"), nullable=False), sa.Column("pages_discovered", sa.Integer(), nullable=False, server_default="0"), sa.Column("pages_crawled", sa.Integer(), nullable=False, server_default="0"), sa.Column("pages_failed", sa.Integer(), nullable=False, server_default="0"), sa.Column("pages_indexed", sa.Integer(), nullable=False, server_default="0"), sa.Column("scheduled_at", sa.DateTime(timezone=True)), sa.Column("started_at", sa.DateTime(timezone=True)), sa.Column("completed_at", sa.DateTime(timezone=True)), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False), sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False))
    op.create_index("ix_crawl_jobs_status", "crawl_jobs", ["status"])
    op.create_table("frontier_urls", sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True), sa.Column("job_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("crawl_jobs.id", ondelete="CASCADE"), nullable=False), sa.Column("url", sa.Text(), nullable=False), sa.Column("canonical_url", sa.Text(), nullable=False), sa.Column("url_hash", sa.String(64), nullable=False), sa.Column("domain", sa.String(255), nullable=False), sa.Column("depth", sa.Integer(), nullable=False), sa.Column("priority", sa.Integer(), nullable=False), sa.Column("status", frontier_status, nullable=False), sa.Column("attempt_count", sa.Integer(), nullable=False), sa.Column("max_attempts", sa.Integer(), nullable=False), sa.Column("next_attempt_at", sa.DateTime(timezone=True), nullable=False), sa.Column("leased_at", sa.DateTime(timezone=True)), sa.Column("discovered_from", sa.Text()), sa.Column("last_error", sa.Text()), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False), sa.UniqueConstraint("job_id", "url_hash", name="uq_frontier_job_hash"))
    op.create_index("ix_frontier_urls_job_id", "frontier_urls", ["job_id"])
    op.create_index("ix_frontier_urls_domain", "frontier_urls", ["domain"])
    op.create_index("ix_frontier_urls_status", "frontier_urls", ["status"])
    op.create_index("ix_frontier_claim", "frontier_urls", ["job_id", "status", "priority", "next_attempt_at"])
    op.create_table("page_documents", sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True), sa.Column("job_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("crawl_jobs.id", ondelete="CASCADE"), nullable=False), sa.Column("frontier_url_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("frontier_urls.id"), nullable=False), sa.Column("url", sa.Text(), nullable=False), sa.Column("canonical_url", sa.Text(), nullable=False), sa.Column("domain", sa.String(255), nullable=False), sa.Column("title", sa.Text()), sa.Column("meta_description", sa.Text()), sa.Column("headings", sa.JSON(), nullable=False), sa.Column("paragraphs", sa.JSON(), nullable=False), sa.Column("keywords", sa.JSON(), nullable=False), sa.Column("tags", sa.JSON(), nullable=False), sa.Column("categories", sa.JSON(), nullable=False), sa.Column("metadata_json", sa.JSON(), nullable=False), sa.Column("images", sa.JSON(), nullable=False), sa.Column("links", sa.JSON(), nullable=False), sa.Column("structured_data", sa.JSON(), nullable=False), sa.Column("text_content", sa.Text()), sa.Column("raw_html", sa.Text()), sa.Column("status_code", sa.Integer()), sa.Column("content_type", sa.String(255)), sa.Column("response_time_ms", sa.Integer()), sa.Column("content_length", sa.BigInteger()), sa.Column("rendered", sa.Boolean(), nullable=False), sa.Column("indexed_at", sa.DateTime(timezone=True)), sa.Column("crawled_at", sa.DateTime(timezone=True), nullable=False), sa.UniqueConstraint("job_id", "canonical_url", name="uq_document_job_url"))
    op.create_index("ix_page_documents_job_id", "page_documents", ["job_id"])
    op.create_index("ix_page_documents_frontier_url_id", "page_documents", ["frontier_url_id"])
    op.create_index("ix_page_documents_domain", "page_documents", ["domain"])
    op.create_table("crawl_events", sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True), sa.Column("job_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("crawl_jobs.id", ondelete="CASCADE")), sa.Column("level", sa.String(20), nullable=False), sa.Column("event_type", sa.String(50), nullable=False), sa.Column("message", sa.Text(), nullable=False), sa.Column("data", sa.JSON(), nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False))
    op.create_index("ix_crawl_events_job_id", "crawl_events", ["job_id"]); op.create_index("ix_crawl_events_level", "crawl_events", ["level"]); op.create_index("ix_crawl_events_event_type", "crawl_events", ["event_type"]); op.create_index("ix_crawl_events_created_at", "crawl_events", ["created_at"])
    op.create_table("worker_heartbeats", sa.Column("worker_name", sa.String(255), primary_key=True), sa.Column("queues", sa.JSON(), nullable=False), sa.Column("active_tasks", sa.Integer(), nullable=False), sa.Column("status", sa.String(30), nullable=False), sa.Column("last_seen_at", sa.DateTime(timezone=True), nullable=False))
    op.create_index("ix_worker_heartbeats_last_seen_at", "worker_heartbeats", ["last_seen_at"])


def downgrade() -> None:
    for name in ["worker_heartbeats", "crawl_events", "page_documents", "frontier_urls", "crawl_jobs", "crawl_policies", "users"]:
        op.drop_table(name)
    frontier_status.drop(op.get_bind(), checkfirst=True)
    job_status.drop(op.get_bind(), checkfirst=True)
