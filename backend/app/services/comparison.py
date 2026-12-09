"""Business logic for product search, filtering, sorting, and price comparison."""

from datetime import datetime, timezone
from decimal import Decimal
from typing import Literal

from sqlalchemy import or_, select
from sqlalchemy.orm import Session, selectinload

from app.models import Brand, Platform, PriceHistory, Product, ProductPrice
from app.schemas.product import (
    ComparisonSummary,
    PlatformPriceOut,
    PriceHistoryPoint,
    ProductHistoryResponse,
    ProductOut,
)


def format_freshness(timestamp: datetime | None, now: datetime | None = None) -> str:
    """Return an honest, human-readable freshness label without misleading timestamps."""
    if timestamp is None:
        return "Timestamp unavailable"

    reference = now or datetime.now(timezone.utc)
    ts = timestamp if timestamp.tzinfo else timestamp.replace(tzinfo=timezone.utc)
    delta_seconds = max(0, int((reference - ts).total_seconds()))

    if delta_seconds < 60:
        return "Updated just now"
    if delta_seconds < 3600:
        return f"Updated {delta_seconds // 60}m ago"
    if delta_seconds < 86400:
        return f"Updated {delta_seconds // 3600}h ago"
    days = delta_seconds // 86400
    return f"Stale ({days}d ago)"


def calculate_discount(
    current_price: Decimal, original_price: Decimal | None
) -> tuple[float | None, float | None]:
    """Compute (discount_amount, discount_percent) when original_price > current_price."""
    if original_price is None or original_price <= current_price or original_price <= 0:
        return None, None
    amount = round(float(original_price - current_price), 2)
    percent = round(float((original_price - current_price) / original_price * 100), 1)
    return amount, percent


def build_comparison_summary(price_items: list[PlatformPriceOut]) -> ComparisonSummary:
    """
    Identify the lowest available price across platforms.
    - Excludes unavailable products from winning the lowest price.
    - Supports equal-price ties by returning all winning platform names.
    """
    available = [p for p in price_items if p.is_available]
    if not available:
        return ComparisonSummary(available_platform_count=0)

    min_price = min(p.current_price for p in available)
    max_price = max(p.current_price for p in available)
    winners = [p.platform_name for p in available if p.current_price == min_price]

    for item in price_items:
        item.is_lowest_price = item.is_available and item.current_price == min_price

    return ComparisonSummary(
        lowest_price=min_price,
        lowest_price_platforms=winners,
        is_tie=len(winners) > 1,
        highest_available_price=max_price,
        price_difference=round(max_price - min_price, 2),
        available_platform_count=len(available),
    )


def _to_product_out(
    product: Product,
    platform_slug: str | None = None,
    available_only: bool = False,
) -> ProductOut:
    """Map an ORM Product into a ProductOut with computed comparison metrics."""
    primary_image = next(
        (img.image_url for img in product.images if img.is_primary),
        product.images[0].image_url if product.images else None,
    )

    price_items: list[PlatformPriceOut] = []
    for price_row in product.prices:
        if not price_row.platform.is_active:
            continue
        if platform_slug and price_row.platform.slug != platform_slug.lower():
            continue
        if available_only and not price_row.is_available:
            continue

        discount_amount, discount_percent = calculate_discount(
            price_row.current_price, price_row.original_price
        )
        price_items.append(
            PlatformPriceOut(
                platform_id=price_row.platform.id,
                platform_name=price_row.platform.name,
                platform_slug=price_row.platform.slug,
                logo_url=price_row.platform.logo_url,
                current_price=float(price_row.current_price),
                original_price=(
                    float(price_row.original_price) if price_row.original_price is not None else None
                ),
                discount_amount=discount_amount,
                discount_percent=discount_percent,
                is_available=price_row.is_available,
                is_lowest_price=False,
                is_mock_data=price_row.is_mock_data,
                source_type=price_row.source_type,
                last_updated_at=price_row.last_updated_at,
                freshness_label=format_freshness(price_row.last_updated_at),
            )
        )

    # Keep platform order deterministic (alphabetical by platform name)
    price_items.sort(key=lambda item: item.platform_name.lower())
    comparison = build_comparison_summary(price_items)

    return ProductOut(
        id=product.id,
        name=product.name,
        slug=product.slug,
        brand_name=product.brand.name,
        pack_size=product.pack_size,
        category=product.category,
        description=product.description,
        image_url=primary_image,
        prices=price_items,
        comparison=comparison,
    )


def list_products(
    db: Session,
    q: str | None = None,
    platform: str | None = None,
    available_only: bool = False,
    sort: Literal["price_asc", "price_desc", "name_asc"] = "price_asc",
) -> list[ProductOut]:
    """Query, filter, compare, and sort grocery products."""
    stmt = (
        select(Product)
        .join(Brand)
        .options(
            selectinload(Product.brand),
            selectinload(Product.images),
            selectinload(Product.prices).selectinload(ProductPrice.platform),
        )
    )

    cleaned_q = q.strip() if q else ""
    if cleaned_q:
        # Match every search token across product name, brand, or category
        for token in cleaned_q.split():
            pattern = f"%{token}%"
            stmt = stmt.where(
                or_(
                    Product.name.ilike(pattern),
                    Brand.name.ilike(pattern),
                    Product.category.ilike(pattern),
                )
            )

    products = db.scalars(stmt).unique().all()

    results: list[ProductOut] = []
    for product in products:
        mapped = _to_product_out(product, platform_slug=platform, available_only=available_only)
        # Skip products that have no matching prices after platform/availability filtering
        if (platform or available_only) and not mapped.prices:
            continue
        results.append(mapped)

    if sort == "name_asc":
        results.sort(key=lambda item: item.name.lower())
    elif sort == "price_desc":
        results.sort(
            key=lambda item: (
                item.comparison.lowest_price is None,
                -(item.comparison.lowest_price or 0.0),
                item.name.lower(),
            )
        )
    else:  # price_asc
        results.sort(
            key=lambda item: (
                item.comparison.lowest_price is None,
                item.comparison.lowest_price if item.comparison.lowest_price is not None else float("inf"),
                item.name.lower(),
            )
        )

    return results


def get_product_detail(db: Session, product_id: int) -> ProductOut | None:
    """Fetch a single product with full platform price comparison."""
    stmt = (
        select(Product)
        .where(Product.id == product_id)
        .options(
            selectinload(Product.brand),
            selectinload(Product.images),
            selectinload(Product.prices).selectinload(ProductPrice.platform),
        )
    )
    product = db.scalar(stmt)
    if not product:
        return None
    return _to_product_out(product)


def get_product_history(
    db: Session, product_id: int, platform_slug: str | None = None
) -> ProductHistoryResponse | None:
    """Fetch historical price snapshots for a product ordered newest-first."""
    product = db.scalar(select(Product).where(Product.id == product_id))
    if not product:
        return None

    stmt = (
        select(PriceHistory)
        .join(Platform)
        .where(PriceHistory.product_id == product_id)
        .options(selectinload(PriceHistory.platform))
        .order_by(PriceHistory.recorded_at.desc())
    )
    if platform_slug:
        stmt = stmt.where(Platform.slug == platform_slug.lower())

    rows = db.scalars(stmt).all()
    history = [
        PriceHistoryPoint(
            platform_name=row.platform.name,
            platform_slug=row.platform.slug,
            price=float(row.price),
            original_price=float(row.original_price) if row.original_price is not None else None,
            is_available=row.is_available,
            recorded_at=row.recorded_at,
        )
        for row in rows
    ]

    return ProductHistoryResponse(
        product_id=product.id,
        product_name=product.name,
        history=history,
    )
