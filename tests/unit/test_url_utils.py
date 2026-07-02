import pytest

from app.services.url_utils import canonicalize_url, domain_for, url_hash


def test_canonicalize_removes_fragment_and_tracking_params() -> None:
    assert canonicalize_url("HTTPS://Example.COM:443/docs/?utm_source=x&b=2&a=1#top") == "https://example.com/docs/?a=1&b=2"


def test_relative_url_is_resolved() -> None:
    assert canonicalize_url("/about", "https://example.com/docs/") == "https://example.com/about"


def test_unsupported_scheme_is_rejected() -> None:
    with pytest.raises(ValueError):
        canonicalize_url("javascript:alert(1)")


def test_hash_and_domain_are_stable() -> None:
    assert url_hash("https://example.com/") == url_hash("https://example.com/")
    assert domain_for("https://Sub.Example.com/path") == "sub.example.com"
