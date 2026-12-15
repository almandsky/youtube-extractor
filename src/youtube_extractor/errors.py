class ExtractorError(Exception):
    """A problem to show the user as one message, without a traceback."""


class RetryLater(ExtractorError):
    """YouTube refused the request (rate limit, blocked IP, network). The same request may work later."""
