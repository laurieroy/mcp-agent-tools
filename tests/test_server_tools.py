"""Tests 1-3: public server tool behavior."""

import json
from pathlib import Path

import httpx
import pytest

from src.server.tools.math_tool import calculate_expression
from src.server.tools.sql_tool import query_database
from src.server.tools.weather_tool import FORECAST_URL, GEOCODING_URL, get_current_weather

FIXTURES = Path(__file__).parent / "fixtures"


def test_sql_read_accuracy():
    result = query_database(
        "SELECT id, sku, quantity, total FROM orders WHERE id = 4492"
    )
    assert result.splitlines() == [
        "id | sku | quantity | total",
        "4492 | SKU-90210 | 100 | 12800.0",
    ]
    assert query_database(
        "SELECT sku, warehouse_city, quantity FROM inventory "
        "WHERE sku = 'SKU-90210' AND warehouse_city = 'Seattle'"
    ).splitlines() == [
        "sku | warehouse_city | quantity",
        "SKU-90210 | Seattle | 500",
    ]


@pytest.mark.asyncio
async def test_weather_api_integration(monkeypatch):
    requests = []

    def respond(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        fixture = (
            "open_meteo_geocoding_seattle.json"
            if str(request.url).startswith(GEOCODING_URL)
            else "open_meteo_forecast_seattle.json"
        )
        return httpx.Response(200, json=json.loads((FIXTURES / fixture).read_text()))

    real_client = httpx.AsyncClient

    def mocked_client(*args, **kwargs):
        return real_client(*args, transport=httpx.MockTransport(respond), **kwargs)

    monkeypatch.setattr("src.server.tools.weather_tool.httpx.AsyncClient", mocked_client)
    result = json.loads(await get_current_weather("Seattle"))
    assert len(requests) == 2
    assert requests[0].url.params["name"] == "Seattle"
    assert requests[1].url.params["latitude"] == "47.60621"
    assert requests[1].url.params["timezone"] == "auto"
    assert result == {
        "city": "Seattle",
        "country": "US",
        "time": "2026-12-01T13:15",
        "temperature": "9.5 \N{DEGREE SIGN}C",
        "conditions": "Partly cloudy",
        "precipitation": "0.0 mm",
        "wind_speed": "8.8 km/h",
    }


def test_math_evaluator_precision():
    assert calculate_expression("2 + 3 * (4 - 1) ** 2") == "29"