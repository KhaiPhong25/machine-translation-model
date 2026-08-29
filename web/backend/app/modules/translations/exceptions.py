"""Domain exceptions raised by article translation."""


class TranslationInputError(Exception):
    """Raised when a source article does not contain translatable English text."""


class TranslationModelUnavailableError(Exception):
    """Raised when the configured translation model cannot produce a result."""


class TranslationNotFoundError(Exception):
    """Raised when a translation does not belong to the requesting user or does not exist."""
