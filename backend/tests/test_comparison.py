from datetime import datetime, timedelta, timezone
from decimal import Decimal

from app.schemas.product import PlatformPriceOut
from app.services.comparison import (
    build_comparison_summary,
    calculate_discount,
    format_freshness,
)


def _make_price(
    platform_name: str,
    price: float,
    is_available: bool = True,
) -> PlatformPriceOut:
    return PlatformPriceOut(
        platform_id=1 if platform_name == "Blinkit" else 2,
        platform_name=platform_name,
        platform_slug=platform_name.lower(),
        current_price=price,
        is_available=is_available,
        freshness_label="Updated 5m ago",
    )


def test_lowest_price_selects_cheapest_available():
    prices = [_make_price("Blinkit", 34.0), _make_price("Zepto", 32.0)]
    summary = build_comparison_summary(prices)

    assert summary.lowest_price == 32.0
    assert summary.lowest_price_platforms == ["Zepto"]
    assert summary.is_tie is False
    assert summary.price_difference == 2.0
    assert prices[0].is_lowest_price is False
    assert prices[1].is_lowest_price is True


def test_unavailable_cheaper_product_is_excluded():
    """An out-of-stock platform must never be highlighted as the cheapest option."""
    prices = [
        _make_price("Blinkit", 34.0, is_available=True),
        _make_price("Zepto", 25.0, is_available=False),
    ]
    summary = build_comparison_summary(prices)

    assert summary.lowest_price == 34.0
    assert summary.lowest_price_platforms == ["Blinkit"]
    assert summary.available_platform_count == 1
    assert prices[0].is_lowest_price is True
    assert prices[1].is_lowest_price is False


def test_equal_prices_handle_tie_cleanly():
    prices = [_make_price("Blinkit", 30.0), _make_price("Zepto", 30.0)]
    summary = build_comparison_summary(prices)

    assert summary.lowest_price == 30.0
    assert summary.is_tie is True
    assert set(summary.lowest_price_platforms) == {"Blinkit", "Zepto"}
    assert summary.price_difference == 0.0
    assert all(p.is_lowest_price for p in prices)


def test_all_unavailable_returns_no_lowest_price():
    prices = [
        _make_price("Blinkit", 34.0, is_available=False),
        _make_price("Zepto", 32.0, is_available=False),
    ]
    summary = build_comparison_summary(prices)

    assert summary.lowest_price is None
    assert summary.lowest_price_platforms == []
    assert summary.available_platform_count == 0
    assert all(not p.is_lowest_price for p in prices)


def test_calculate_discount():
    amount, percent = calculate_discount(Decimal("259.00"), Decimal("295.00"))
    assert amount == 36.0
    assert percent == 12.2

    assert calculate_discount(Decimal("15.00"), Decimal("15.00")) == (None, None)
    assert calculate_discount(Decimal("15.00"), None) == (None, None)


def test_format_freshness_handles_missing_and_stale():
    now = datetime(2026, 12, 9, 12, 0, tzinfo=timezone.utc)
    assert format_freshness(None, now=now) == "Timestamp unavailable"
    assert format_freshness(now - timedelta(seconds=30), now=now) == "Updated just now"
    assert format_freshness(now - timedelta(minutes=12), now=now) == "Updated 12m ago"
    assert format_freshness(now - timedelta(days=2), now=now) == "Stale (2d ago)"
