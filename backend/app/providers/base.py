"""Provider adapter contract, rate limiter, and cross-platform product matching helpers."""

import re
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal


@dataclass(slots=True)
class ProviderPriceRecord:
    """Normalized price record returned by every platform provider adapter."""

    platform_slug: str
    product_slug: str
    raw_title: str
    pack_size: str
    current_price: Decimal
    original_price: Decimal | None
    is_available: bool
    source_type: str
    fetched_at: datetime


class RateLimiter:
    """Simple interval-based rate limiter to avoid hammering upstream endpoints."""

    def __init__(self, min_interval_seconds: float = 0.05) -> None:
        self.min_interval_seconds = min_interval_seconds
        self._last_call: float = 0.0

    def wait(self) -> None:
        elapsed = time.monotonic() - self._last_call
        if elapsed < self.min_interval_seconds:
            time.sleep(self.min_interval_seconds - elapsed)
        self._last_call = time.monotonic()


def normalize_product_key(title: str, pack_size: str) -> str:
    """Normalize a raw product title + pack size into a canonical matching key."""
    combined = f"{title} {pack_size}".lower()
    cleaned = re.sub(r"[^a-z0-9]+", " ", combined).strip()
    return cleaned


class BasePriceProvider(ABC):
    """Abstract base class that all platform adapters (mock or real) must implement."""

    platform_slug: str

    def __init__(self, rate_limiter: RateLimiter | None = None) -> None:
        self.rate_limiter = rate_limiter or RateLimiter()

    @abstractmethod
    def fetch_prices(self) -> list[ProviderPriceRecord]:
        """Fetch and normalize product prices for this platform."""

    @staticmethod
    def now_utc() -> datetime:
        return datetime.now(timezone.utc)
