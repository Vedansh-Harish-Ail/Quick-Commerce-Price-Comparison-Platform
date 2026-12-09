"""Mock Zepto provider demonstrating BeautifulSoup HTML parsing & normalization."""

from decimal import Decimal
from pathlib import Path

from bs4 import BeautifulSoup

from app.providers.base import BasePriceProvider, ProviderPriceRecord

FIXTURE_PATH = Path(__file__).resolve().parent / "fixtures" / "zepto_catalog.html"


def _parse_rupee_amount(raw_text: str | None) -> Decimal | None:
    if not raw_text:
        return None
    cleaned = raw_text.replace("₹", "").replace(",", "").strip()
    return Decimal(cleaned) if cleaned else None


class ZeptoMockProvider(BasePriceProvider):
    """Parses a local HTML fixture with BeautifulSoup to demonstrate HTML extraction."""

    platform_slug = "zepto"

    def __init__(self, fixture_path: Path = FIXTURE_PATH, **kwargs) -> None:
        super().__init__(**kwargs)
        self.fixture_path = fixture_path

    def fetch_prices(self) -> list[ProviderPriceRecord]:
        self.rate_limiter.wait()
        if not self.fixture_path.exists():
            raise FileNotFoundError(f"Zepto HTML fixture missing at {self.fixture_path}")

        html = self.fixture_path.read_text(encoding="utf-8")
        soup = BeautifulSoup(html, "html.parser")
        fetched_at = self.now_utc()
        records: list[ProviderPriceRecord] = []

        for card in soup.select("article.product-card"):
            slug = card.get("data-slug", "").strip()
            title_el = card.select_one(".product-title")
            pack_el = card.select_one(".pack-size")
            selling_el = card.select_one(".selling-price")
            mrp_el = card.select_one(".mrp-price")

            current_price = _parse_rupee_amount(selling_el.text if selling_el else None)
            if not slug or current_price is None:
                continue

            records.append(
                ProviderPriceRecord(
                    platform_slug=self.platform_slug,
                    product_slug=slug,
                    raw_title=title_el.text.strip() if title_el else slug,
                    pack_size=pack_el.text.strip() if pack_el else "",
                    current_price=current_price,
                    original_price=_parse_rupee_amount(mrp_el.text if mrp_el else None),
                    is_available=card.get("data-available", "true").lower() == "true",
                    source_type="mock_html_fixture",
                    fetched_at=fetched_at,
                )
            )
        return records
