from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Platform, Product, ProductPrice


def test_health_endpoint(client: TestClient):
    res = client.get("/api/v1/health")
    assert res.status_code == 200
    assert res.json() == {"status": "ok", "database": "connected"}


def test_list_all_five_seeded_products(client: TestClient):
    res = client.get("/api/v1/products")
    assert res.status_code == 200
    data = res.json()
    assert data["total"] == 5

    # Default sort is price_asc: Maggi (₹14) should be first, Aashirvaad Atta (₹259) last
    assert data["items"][0]["slug"] == "maggi-70g"
    assert data["items"][0]["comparison"]["lowest_price"] == 14.0
    assert data["items"][0]["comparison"]["lowest_price_platforms"] == ["Blinkit"]

    assert data["items"][-1]["slug"] == "aashirvaad-atta-5kg"
    assert data["items"][-1]["comparison"]["lowest_price"] == 259.0
    assert data["items"][-1]["comparison"]["lowest_price_platforms"] == ["Zepto"]


def test_case_insensitive_search(client: TestClient):
    res = client.get("/api/v1/products", params={"q": "aMuL mIlK"})
    assert res.status_code == 200
    data = res.json()
    assert data["total"] == 1
    assert data["items"][0]["slug"] == "amul-milk-500ml"
    assert data["items"][0]["comparison"]["lowest_price"] == 32.0


def test_empty_search_and_no_results(client: TestClient):
    res_empty = client.get("/api/v1/products", params={"q": "   "})
    assert res_empty.status_code == 200
    assert res_empty.json()["total"] == 5

    res_none = client.get("/api/v1/products", params={"q": "nonexistent-grocery-item"})
    assert res_none.status_code == 200
    assert res_none.json()["total"] == 0
    assert res_none.json()["items"] == []


def test_sort_price_desc_and_platform_filter(client: TestClient):
    res = client.get("/api/v1/products", params={"sort": "price_desc", "platform": "zepto"})
    assert res.status_code == 200
    items = res.json()["items"]
    assert len(items) == 5
    assert items[0]["slug"] == "aashirvaad-atta-5kg"
    assert all(len(item["prices"]) == 1 and item["prices"][0]["platform_slug"] == "zepto" for item in items)


def test_available_only_filter_excludes_out_of_stock(client: TestClient, db_session: Session):
    zepto = db_session.scalar(select(Platform).where(Platform.slug == "zepto"))
    maggi = db_session.scalar(select(Product).where(Product.slug == "maggi-70g"))
    price = db_session.scalar(
        select(ProductPrice).where(
            ProductPrice.product_id == maggi.id,
            ProductPrice.platform_id == zepto.id,
        )
    )
    price.is_available = False
    db_session.commit()

    res = client.get("/api/v1/products", params={"q": "Maggi", "available_only": True})
    assert res.status_code == 200
    maggi_item = res.json()["items"][0]
    assert len(maggi_item["prices"]) == 1
    assert maggi_item["prices"][0]["platform_slug"] == "blinkit"


def test_product_detail_and_history_endpoints(client: TestClient):
    list_res = client.get("/api/v1/products", params={"q": "Tata Salt"})
    product_id = list_res.json()["items"][0]["id"]

    detail_res = client.get(f"/api/v1/products/{product_id}")
    assert detail_res.status_code == 200
    assert detail_res.json()["brand_name"] == "Tata"

    history_res = client.get(f"/api/v1/products/{product_id}/history")
    assert history_res.status_code == 200
    assert len(history_res.json()["history"]) == 6  # 3 snapshots x 2 platforms


def test_invalid_inputs_return_structured_errors(client: TestClient):
    bad_sort = client.get("/api/v1/products", params={"sort": "invalid_sort"})
    assert bad_sort.status_code == 422
    assert bad_sort.json()["error"] == "Validation Error"

    bad_id = client.get("/api/v1/products/0")
    assert bad_id.status_code == 422

    not_found = client.get("/api/v1/products/999999")
    assert not_found.status_code == 404
