from fastapi.testclient import TestClient

from app.providers.blinkit_mock import BlinkitMockProvider
from app.providers.http_client import build_retrying_session
from app.providers.zepto_mock import ZeptoMockProvider


def test_blinkit_json_adapter_paginates_all_five_items():
    records = BlinkitMockProvider().fetch_prices()
    assert len(records) == 5
    by_slug = {r.product_slug: r for r in records}
    assert float(by_slug["amul-milk-500ml"].current_price) == 34.0
    assert float(by_slug["maggi-70g"].current_price) == 14.0
    assert by_slug["amul-milk-500ml"].source_type == "mock_json_fixture"


def test_retrying_http_session_configures_retry_adapter():
    session = build_retrying_session(max_retries=3, backoff_factor=0.5)
    adapter = session.get_adapter("https://example.com")
    assert adapter.max_retries.total == 3
    assert 429 in adapter.max_retries.status_forcelist


def test_zepto_html_adapter_parses_all_five_items():
    records = ZeptoMockProvider().fetch_prices()
    assert len(records) == 5
    by_slug = {r.product_slug: r for r in records}
    assert float(by_slug["amul-milk-500ml"].current_price) == 32.0
    assert by_slug["amul-milk-500ml"].source_type == "mock_html_fixture"


def test_provider_refresh_endpoint_updates_prices_and_history(client: TestClient):
    res = client.post("/api/v1/providers/refresh")
    assert res.status_code == 200
    data = res.json()
    assert set(data["refreshed_platforms"]) == {"blinkit", "zepto"}
    assert data["records_processed"] == 10
    assert data["errors"] == []
