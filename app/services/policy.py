import re
from pathlib import PurePosixPath
from urllib.parse import urlparse

from app.core.exceptions import PolicyDenied
from app.models import CrawlPolicy
from app.services.url_utils import domain_for


def _domain_matches(domain: str, configured: str) -> bool:
    return domain == configured or domain.endswith(f".{configured}")


def enforce_policy(url: str, depth: int, policy: CrawlPolicy) -> None:
    domain = domain_for(url)
    if depth > policy.max_depth:
        raise PolicyDenied("Maximum crawl depth exceeded")
    if policy.allowed_domains and not any(_domain_matches(domain, item) for item in policy.allowed_domains):
        raise PolicyDenied("Domain is outside the allow list")
    if any(_domain_matches(domain, item) for item in policy.blocked_domains):
        raise PolicyDenied("Domain is on the block list")
    path = urlparse(url).path.lower()
    if PurePosixPath(path).suffix in {item.lower() for item in policy.blocked_extensions}:
        raise PolicyDenied("File extension is blocked")
    if policy.allow_patterns and not any(re.search(pattern, url) for pattern in policy.allow_patterns):
        raise PolicyDenied("URL does not match allowed patterns")
    if any(re.search(pattern, url) for pattern in policy.block_patterns):
        raise PolicyDenied("URL matches a blocked pattern")
