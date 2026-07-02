import pytest

from app.core.exceptions import PolicyDenied
from app.models import CrawlPolicy
from app.services.policy import enforce_policy


def policy(**overrides) -> CrawlPolicy:
    values = {"name": "test", "allowed_domains": ["example.com"], "blocked_domains": [], "allow_patterns": [], "block_patterns": [], "blocked_extensions": [".pdf"], "max_depth": 2}
    values.update(overrides)
    return CrawlPolicy(**values)


def test_allowed_subdomain() -> None:
    enforce_policy("https://docs.example.com/start", 1, policy())


def test_rejects_external_domain() -> None:
    with pytest.raises(PolicyDenied):
        enforce_policy("https://bad.test", 1, policy())


def test_rejects_depth_and_file_extensions() -> None:
    with pytest.raises(PolicyDenied):
        enforce_policy("https://example.com/x", 3, policy())
    with pytest.raises(PolicyDenied):
        enforce_policy("https://example.com/manual.pdf", 1, policy())
