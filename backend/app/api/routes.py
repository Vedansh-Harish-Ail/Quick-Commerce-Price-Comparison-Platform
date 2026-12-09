from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Path, Query, status
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models import Platform
from app.providers.refresh_service import refresh_prices_from_providers
from app.schemas.product import (
    PlatformOut,
    ProductHistoryResponse,
    ProductListResponse,
    ProductOut,
    RefreshResult,
)
from app.services.comparison import (
    get_product_detail,
    get_product_history,
    list_products,
)

router = APIRouter(prefix="/api/v1")


@router.get("/health", tags=["Health"])
def health_check(db: Session = Depends(get_db)) -> dict[str, str]:
    """Verify API and PostgreSQL database connectivity."""
    try:
        db.execute(text("SELECT 1"))
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database connection failed",
        ) from exc
    return {"status": "ok", "database": "connected"}


@router.get("/platforms", response_model=list[PlatformOut], tags=["Platforms"])
def get_platforms(db: Session = Depends(get_db)) -> list[PlatformOut]:
    """List all active quick-commerce platforms."""
    platforms = db.scalars(
        select(Platform).where(Platform.is_active.is_(True)).order_by(Platform.name)
    ).all()
    return [
        PlatformOut(
            id=p.id,
            name=p.name,
            slug=p.slug,
            logo_url=p.logo_url,
            is_active=p.is_active,
        )
        for p in platforms
    ]


@router.get("/products", response_model=ProductListResponse, tags=["Products"])
def search_and_compare_products(
    q: str | None = Query(default=None, max_length=120, description="Case-insensitive search term"),
    platform: str | None = Query(default=None, max_length=50, description="Filter by platform slug"),
    available_only: bool = Query(default=False, description="Only show in-stock platform prices"),
    sort: Literal["price_asc", "price_desc", "name_asc"] = Query(
        default="price_asc", description="Sort order"
    ),
    db: Session = Depends(get_db),
) -> ProductListResponse:
    """Search grocery products and return platform price comparisons."""
    items = list_products(
        db=db,
        q=q,
        platform=platform,
        available_only=available_only,
        sort=sort,
    )
    return ProductListResponse(
        total=len(items),
        query=q.strip() if q else None,
        sort=sort,
        items=items,
    )


@router.get("/products/{product_id}", response_model=ProductOut, tags=["Products"])
def get_product(
    product_id: int = Path(..., gt=0, description="Product ID"),
    db: Session = Depends(get_db),
) -> ProductOut:
    """Retrieve a single product and its platform price comparison."""
    product = get_product_detail(db=db, product_id=product_id)
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Product with id {product_id} was not found.",
        )
    return product


@router.get("/products/{product_id}/history", response_model=ProductHistoryResponse, tags=["Products"])
def get_history(
    product_id: int = Path(..., gt=0, description="Product ID"),
    platform: str | None = Query(default=None, max_length=50),
    db: Session = Depends(get_db),
) -> ProductHistoryResponse:
    """Retrieve historical price snapshots for a product."""
    history = get_product_history(db=db, product_id=product_id, platform_slug=platform)
    if not history:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Product with id {product_id} was not found.",
        )
    return history


@router.post("/providers/refresh", response_model=RefreshResult, tags=["Providers"])
def refresh_provider_prices(db: Session = Depends(get_db)) -> RefreshResult:
    """Trigger all registered provider adapters to refresh prices and append history."""
    return refresh_prices_from_providers(db=db)
