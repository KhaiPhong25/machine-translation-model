"""Domain exceptions raised by article browsing business logic."""


class ArticleNotFoundError(Exception):
    """Raised when a published article is unavailable to public users."""
