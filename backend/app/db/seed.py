"""Idempotent database seeder for the 5 required assessment products."""

from datetime import datetime, timedelta, timezone
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import SessionLocal
from app.models import Brand, Platform, PriceHistory, Product, ProductImage, ProductPrice


SAMPLE_PRODUCTS = [
    {
        "brand": ("Amul", "amul"),
        "name": "Amul Taaza Toned Milk 500ml",
        "slug": "amul-milk-500ml",
        "pack_size": "500ml",
        "category": "Dairy & Milk",
        "description": "Fresh pasteurised toned milk pouch, ideal for daily tea, coffee, and cooking.",
        "image_url": "/images/amul-milk.svg",
        "prices": {
            "blinkit": {"current": Decimal("34.00"), "original": Decimal("35.00"), "available": True},
            "zepto": {"current": Decimal("32.00"), "original": Decimal("35.00"), "available": True},
        },
    },
    {
        "brand": ("Tata", "tata"),
        "name": "Tata Salt Vacuum Evaporated Iodised 1kg",
        "slug": "tata-salt-1kg",
        "pack_size": "1kg",
        "category": "Staples & Spices",
        "description": "India's trusted iodised salt with balanced sodium and consistent purity.",
        "image_url": "/images/tata-salt.svg",
        "prices": {
            "blinkit": {"current": Decimal("28.00"), "original": Decimal("30.00"), "available": True},
            "zepto": {"current": Decimal("26.00"), "original": Decimal("30.00"), "available": True},
        },
    },
    {
        "brand": ("Aashirvaad", "aashirvaad"),
        "name": "Aashirvaad Shudh Chakki Atta 5kg",
        "slug": "aashirvaad-atta-5kg",
        "pack_size": "5kg",
        "category": "Atta, Rice & Dal",
        "description": "100% whole wheat flour ground using traditional chakki process for soft rotis.",
        "image_url": "/images/aashirvaad-atta.svg",
        "prices": {
            "blinkit": {"current": Decimal("265.00"), "original": Decimal("295.00"), "available": True},
            "zepto": {"current": Decimal("259.00"), "original": Decimal("295.00"), "available": True},
        },
    },
    {
        "brand": ("Fortune", "fortune"),
        "name": "Fortune Sunlite Refined Sunflower Oil 1L",
        "slug": "fortune-oil-1l",
        "pack_size": "1L",
        "category": "Edible Oils",
        "description": "Light, healthy refined sunflower oil fortified with Vitamins A and D.",
        "image_url": "/images/fortune-oil.svg",
        "prices": {
            "blinkit": {"current": Decimal("145.00"), "original": Decimal("165.00"), "available": True},
            "zepto": {"current": Decimal("149.00"), "original": Decimal("165.00"), "available": True},
        },
    },
    {
        "brand": ("Maggi", "maggi"),
        "name": "Maggi 2-Minute Masala Instant Noodles 70g",
        "slug": "maggi-70g",
        "pack_size": "70g",
        "category": "Snacks & Instant Food",
        "description": "Classic masala instant noodles ready in 2 minutes.",
        "image_url": "/images/maggi-70g.svg",
        "prices": {
            "blinkit": {"current": Decimal("14.00"), "original": Decimal("15.00"), "available": True},
            "zepto": {"current": Decimal("15.00"), "original": Decimal("15.00"), "available": True},
        },
    },
]


def seed_database(db: Session) -> None:
    """Populate platforms, brands, products, current prices, and sample price history."""
    now = datetime.now(timezone.utc)

    # 1. Seed Platforms
    platforms_data = [
        {"name": "Blinkit", "slug": "blinkit", "logo_url": "/images/blinkit-logo.svg"},
        {"name": "Zepto", "slug": "zepto", "logo_url": "/images/zepto-logo.svg"},
    ]
    platform_map: dict[str, Platform] = {}
    for p_data in platforms_data:
        platform = db.scalar(select(Platform).where(Platform.slug == p_data["slug"]))
        if not platform:
            platform = Platform(**p_data, is_active=True)
            db.add(platform)
            db.flush()
        platform_map[p_data["slug"]] = platform

    # 2. Seed Brands, Products, Images, Prices, and History
    for item in SAMPLE_PRODUCTS:
        brand_name, brand_slug = item["brand"]
        brand = db.scalar(select(Brand).where(Brand.slug == brand_slug))
        if not brand:
            brand = Brand(name=brand_name, slug=brand_slug)
            db.add(brand)
            db.flush()

        product = db.scalar(select(Product).where(Product.slug == item["slug"]))
        if not product:
            product = Product(
                brand_id=brand.id,
                name=item["name"],
                slug=item["slug"],
                pack_size=item["pack_size"],
                category=item["category"],
                description=item["description"],
            )
            db.add(product)
            db.flush()

            db.add(
                ProductImage(
                    product_id=product.id,
                    image_url=item["image_url"],
                    alt_text=item["name"],
                    is_primary=True,
                    sort_order=0,
                )
            )

        for platform_slug, price_info in item["prices"].items():
            platform = platform_map[platform_slug]
            existing_price = db.scalar(
                select(ProductPrice).where(
                    ProductPrice.product_id == product.id,
                    ProductPrice.platform_id == platform.id,
                )
            )
            if not existing_price:
                db.add(
                    ProductPrice(
                        product_id=product.id,
                        platform_id=platform.id,
                        current_price=price_info["current"],
                        original_price=price_info["original"],
                        is_available=price_info["available"],
                        is_mock_data=True,
                        source_type="mock_fixture",
                        last_updated_at=now - timedelta(minutes=12),
                    )
                )

                # Add 2 prior historical snapshots so Price History has realistic trend data
                for days_ago, delta in [(7, Decimal("2.00")), (3, Decimal("1.00")), (0, Decimal("0.00"))]:
                    db.add(
                        PriceHistory(
                            product_id=product.id,
                            platform_id=platform.id,
                            price=price_info["current"] + delta,
                            original_price=price_info["original"],
                            is_available=price_info["available"],
                            recorded_at=now - timedelta(days=days_ago, minutes=12),
                        )
                    )

    db.commit()


if __name__ == "__main__":
    with SessionLocal() as session:
        seed_database(session)
    print("Seeded quick_commerce_db with 5 assessment products successfully.")
