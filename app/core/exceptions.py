class CrawlError(Exception):
    """Base crawler exception."""


class RobotsDenied(CrawlError):
    """Raised when robots.txt denies a URL."""


class PolicyDenied(CrawlError):
    """Raised when a configured policy denies a URL."""


class OversizedResponse(CrawlError):
    """Raised when a response exceeds configured size."""
