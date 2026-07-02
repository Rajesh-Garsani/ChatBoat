from prometheus_client import Counter, Gauge, Histogram

CRAWL_REQUESTS = Counter("crawler_requests_total", "Fetched URLs", ["domain", "status"])
CRAWL_ERRORS = Counter("crawler_errors_total", "Crawler errors", ["kind"])
CRAWL_DURATION = Histogram("crawler_request_duration_seconds", "HTTP fetch duration", ["domain"])
PAGES_INDEXED = Counter("crawler_pages_indexed_total", "Indexed pages")
FRONTIER_PENDING = Gauge("crawler_frontier_pending", "URLs waiting to be crawled")
ACTIVE_CRAWLS = Gauge("crawler_active_jobs", "Active crawl jobs")
