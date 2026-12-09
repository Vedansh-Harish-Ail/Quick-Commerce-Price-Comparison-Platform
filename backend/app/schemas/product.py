from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class PlatformOut(BaseModel):
    id: int
    name: str
    slug: str
    logo_url: str | None = None
    is_active: bool


class PlatformPriceOut(BaseModel):
    platform_id: int
    platform_name: str
    platform_slug: str
    logo_url: str | None = None
    current_price: float
    original_price: float | None = None
    discount_amount: float | None = None
    discount_percent: float | None = None
    is_available: bool
    is_lowest_price: bool = False
    is_mock_data: bool = True
    source_type: str = "mock_fixture"
    last_updated_at: datetime | None = None
    freshness_label: str


class ComparisonSummary(BaseModel):
    lowest_price: float | None = None
    lowest_price_platforms: list[str] = Field(default_factory=list)
    is_tie: bool = False
    highest_available_price: float | None = None
    price_difference: float | None = None
    available_platform_count: int = 0


class ProductOut(BaseModel):
    id: int
    name: str
    slug: str
    brand_name: str
    pack_size: str
    category: str
    description: str | None = None
    image_url: str | None = None
    prices: list[PlatformPriceOut]
    comparison: ComparisonSummary


class ProductListResponse(BaseModel):
    total: int
    query: str | None = None
    sort: Literal["price_asc", "price_desc", "name_asc"] = "price_asc"
    items: list[ProductOut]


class PriceHistoryPoint(BaseModel):
    platform_name: str
    platform_slug: str
    price: float
    original_price: float | None = None
    is_available: bool
    recorded_at: datetime


class ProductHistoryResponse(BaseModel):
    product_id: int
    product_name: str
    history: list[PriceHistoryPoint]


class RefreshResult(BaseModel):
    refreshed_platforms: list[str]
    records_processed: int
    errors: list[str] = Field(default_factory=list)
    refreshed_at: datetime
