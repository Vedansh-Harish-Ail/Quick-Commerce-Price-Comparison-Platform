"""
Reference adapter demonstrating Playwright browser automation for JS-rendered pages
ONLY where permitted by terms of service / robots.txt.

Never used to bypass CAPTCHA, Cloudflare, or authentication gates.
"""

from decimal import Decimal

from bs4 import BeautifulSoup

from app.providers.base import BasePriceProvider, ProviderPriceRecord


class PlaywrightCatalogAdapter(BasePriceProvider):
    """
    Demonstrates rendering a JS-heavy catalog page with headless Chromium,
    waiting for product cards to hydrate, and parsing the DOM with BeautifulSoup.
    """

    platform_slug = "permitted_js_partner"

    def __init__(self, target_url: str, **kwargs) -> None:
        super().__init__(**kwargs)
        self.target_url = target_url

    def fetch_prices(self) -> list[ProviderPriceRecord]:
        # Lazy import keeps Playwright optional when running mock/API-only environments.
        from playwright.sync_api import sync_playwright

        self.rate_limiter.wait()
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            try:
                page = browser.new_page()
                page.goto(self.target_url, wait_until="networkidle", timeout=15000)
                page.wait_for_selector("article.product-card", timeout=10000)
                html = page.content()
            finally:
                browser.close()

        soup = BeautifulSoup(html, "html.parser")
        fetched_at = self.now_utc()
        records: list[ProviderPriceRecord] = []

        for card in soup.select("article.product-card"):
            slug = card.get("data-slug", "").strip()
            title_el = card.select_one(".product-title")
            price_el = card.select_one(".selling-price")
            if not slug or not price_el:
                continue
            price_text = price_el.text.replace("₹", "").replace(",", "").strip()
            records.append(
                ProviderPriceRecord(
                    platform_slug=self.platform_slug,
                    product_slug=slug,
                    raw_title=title_el.text.strip() if title_el else slug,
                    pack_size="",
                    current_price=Decimal(price_text),
                    original_price=None,
                    is_available=card.get("data-available", "true").lower() == "true",
                    source_type="playwright_permitted_dom",
                    fetched_at=fetched_at,
                )
            )
        return records
