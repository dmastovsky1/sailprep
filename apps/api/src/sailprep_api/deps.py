"""Shared FastAPI dependencies."""

from sailprep.forecast import Fetcher, http_get_json

from .config import get_settings
from .demo import demo_fetch


def get_fetcher() -> Fetcher:
    """The HTTP client used to reach forecast providers. Tests override this."""
    return demo_fetch if get_settings().demo_forecast else http_get_json
