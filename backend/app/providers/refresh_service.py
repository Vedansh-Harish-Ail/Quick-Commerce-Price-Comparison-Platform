"""Service that runs registered price providers, matches products, and updates PostgreSQL."""

from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Platform, PriceHistory, Product, ProductPrice
from app.providers.base import BasePriceProvider, normalize_product_key
from app.providers.blinkit_mock import BlinkitMockProvider
from app.providers.zepto_mock import ZeptoMockProvider
from app.schemas.product import RefreshResult


def get_default_providers() -> list[BasePriceProvider]:
    """Return the active provider adapters."""
    return [BlinkitMockProvider(), ZeptoMockProvider()]


def refresh_prices_from_providers(
    db: Session, providers: list[BasePriceProvider] | None = None
) -> RefreshResult:
    """
    Execute all registered providers, match records to canonical products,
    upsert `product_prices`, and append `price_history` snapshots.
    """
    active_providers = providers if providers is not None else get_default_providers()
    platforms_by_slug = {
        p.slug: p for p in db.scalars(select(Platform)).all()
    }
    products = db.scalars(select(Product)).all()
    products_by_slug = {p.slug: p for p in products}
    products_by_key = {normalize_product_key(p.name, p.pack_size): p for p in products}

    refreshed_platforms: list[str] = []
    errors: list[str] = []
    records_processed = 0

    for provider in active_providers:
        platform = platforms_by_slug.get(provider.platform_slug)
        if not platform:
            errors.append(f"Platform '{provider.platform_slug}' is not registered in database.")
            continue

        try:
            records = provider.fetch_prices()
        except Exception as exc:
            errors.append(f"{provider.platform_slug}: {exc}")
            continue

        for record in records:
            product = products_by_slug.get(record.product_slug) or products_by_key.get(
                normalize_product_key(record.raw_title, record.pack_size)
            )
            if not product:
                continue

            existing_price = db.scalar(
                select(ProductPrice).where(
                    ProductPrice.product_id == product.id,
                    ProductPrice.platform_id == platform.id,
                )
            )
            if existing_price:
                existing_price.current_price = record.current_price
                existing_price.original_price = record.original_price
                existing_price.is_available = record.is_available
                existing_price.is_mock_data = True
                existing_price.source_type = record.source_type
                existing_price.last_updated_at = record.fetched_at
            else:
                db.add(
                    ProductPrice(
                        product_id=product.id,
                        platform_id=platform.id,
                        current_price=record.current_price,
                        original_price=record.original_price,
                        is_available=record.is_available,
                        is_mock_data=True,
                        source_type=record.source_type,
                        last_updated_at=record.fetched_at,
                    )
                )

            db.add(
                PriceHistory(
                    product_id=product.id,
                    platform_id=platform.id,
                    price=record.current_price,
                    original_price=record.original_price,
                    is_available=record.is_available,
                    recorded_at=record.fetched_at,
                )
            )
            records_processed += 1

        refreshed_platforms.append(provider.platform_slug)

    db.commit()
    return RefreshResult(
        refreshed_platforms=refreshed_platforms,
        records_processed=records_processed,
        errors=errors,
        refreshed_at=datetime.now(timezone.utc),
    )
