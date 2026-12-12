"""Reusable HTTP client with connection pooling, timeouts, and exponential backoff retries."""

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry


def build_retrying_session(
    max_retries: int = 3,
    backoff_factor: float = 0.5,
) -> requests.Session:
    """
    Configure a requests.Session that retries transient HTTP errors (429, 5xx)
    without hammering upstream servers.
    """
    retry_strategy = Retry(
        total=max_retries,
        backoff_factor=backoff_factor,
        status_forcelist=[429, 500, 502, 503, 504],
        allowed_methods=["GET"],
    )
    adapter = HTTPAdapter(max_retries=retry_strategy)
    session = requests.Session()
    session.mount("https://", adapter)
    session.mount("http://", adapter)
    session.headers.update({"User-Agent": "QuickCompareBot/1.0 (+authorized-feed)"})
    return session


def fetch_json_with_retry(
    url: str,
    session: requests.Session | None = None,
    timeout_seconds: float = 10.0,
) -> dict:
    """Fetch a JSON endpoint with explicit timeout and structured error propagation."""
    active_session = session or build_retrying_session()
    response = active_session.get(url, timeout=timeout_seconds)
    response.raise_for_status()
    return response.json()
