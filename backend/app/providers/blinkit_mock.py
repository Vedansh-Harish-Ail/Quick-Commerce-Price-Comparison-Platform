"""Mock Blinkit provider demonstrating paginated JSON API parsing & normalization."""

import json
from decimal import Decimal
from pathlib import Path

from app.providers.base import BasePriceProvider, ProviderPriceRecord

FIXTURE_DIR = Path(__file__).resolve().parent / "fixtures"
FIXTURE_PATH = FIXTURE_DIR / "blinkit_response.json"


class BlinkitMockProvider(BasePriceProvider):
    """Reads paginated local JSON fixtures simulating a Blinkit partner/JSON API."""

    platform_slug = "blinkit"

    def __init__(self, fixture_path: Path = FIXTURE_PATH, **kwargs) -> None:
        super().__init__(**kwargs)
        self.fixture_path = fixture_path

    def _load_page(self, page: int) -> dict:
        page_path = (
            self.fixture_path
            if page == 1
            else self.fixture_path.with_name(f"blinkit_response_page{page}.json")
        )
        if not page_path.exists():
            raise FileNotFoundError(f"Blinkit fixture missing at {page_path}")
        return json.loads(page_path.read_text(encoding="utf-8"))

    def fetch_prices(self) -> list[ProviderPriceRecord]:
        fetched_at = self.now_utc()
        records: list[ProviderPriceRecord] = []
        page = 1
        total_pages = 1

        while page <= total_pages:
            self.rate_limiter.wait()
            payload = self._load_page(page)
            pagination = payload.get("pagination", {})
            total_pages = int(pagination.get("total_pages", 1))

            for item in payload.get("items", []):
                records.append(
                    ProviderPriceRecord(
                        platform_slug=self.platform_slug,
                        product_slug=item["product_slug"],
                        raw_title=item["title"],
                        pack_size=item["pack_size"],
                        current_price=Decimal(str(item["price"])),
                        original_price=(
                            Decimal(str(item["mrp"])) if item.get("mrp") is not None else None
                        ),
                        is_available=bool(item.get("in_stock", True)),
                        source_type="mock_json_fixture",
                        fetched_at=fetched_at,
                    )
                )
            page += 1

        return records
