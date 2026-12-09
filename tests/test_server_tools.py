"""Tests 1-3: public server tool behavior."""

import json
from pathlib import Path

import httpx
import pytest

from src.server.tools.errors import ToolInputError
from src.server.tools.math_tool import calculate_expression
from src.server.tools.sql_tool import query_database
from src.server.tools.weather_tool import (
    FORECAST_URL,
    GEOCODING_URL,
    WMO_CODES,
    get_current_weather,
)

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


def test_wmo_codes_cover_every_open_meteo_code():
    assert set(WMO_CODES) == {
        0, 1, 2, 3, 45, 48, 51, 53, 55, 56, 57, 61, 63, 65, 66, 67,
        71, 73, 75, 77, 80, 81, 82, 85, 86, 95, 96, 99,
    }


@pytest.mark.asyncio
async def test_weather_api_integration(monkeypatch):
    requests = []

    def respond(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        fixture = (
            "open_meteo_geocoding_seattle.json"
            if str(request.url).startswith(GEOCODING_URL)
            else "open_meteo_forecast_seattle_us.json"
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
    assert requests[1].url.params["temperature_unit"] == "fahrenheit"
    assert requests[1].url.params["wind_speed_unit"] == "mph"
    assert requests[1].url.params["precipitation_unit"] == "inch"
    assert result == {
        "city": "Seattle",
        "country": "US",
        "time": "2026-12-06T21:15",
        "temperature": "42.6 \N{DEGREE SIGN}F",
        "conditions": "Overcast",
        "precipitation": "0.0 inch",
        "wind_speed": "6.8 mph",
    }


@pytest.mark.asyncio
async def test_weather_retries_rate_limited_request_and_caps_wait(monkeypatch):
    requests = []
    delays = []
    responses = [
        httpx.Response(429, headers={"Retry-After": "999"}),
        httpx.Response(
            200,
            json=json.loads((FIXTURES / "open_meteo_geocoding_seattle.json").read_text()),
        ),
        httpx.Response(
            200,
            json=json.loads((FIXTURES / "open_meteo_forecast_seattle_us.json").read_text()),
        ),
    ]

    def respond(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return responses.pop(0)

    async def fake_sleep(delay: float) -> None:
        delays.append(delay)

    real_client = httpx.AsyncClient

    def mocked_client(*args, **kwargs):
        return real_client(*args, transport=httpx.MockTransport(respond), **kwargs)

    monkeypatch.setattr("src.server.tools.weather_tool.httpx.AsyncClient", mocked_client)
    monkeypatch.setattr("src.server.tools.weather_tool.asyncio.sleep", fake_sleep)

    result = json.loads(await get_current_weather("Seattle"))

    assert len(requests) == 3
    assert delays == [2.0]
    assert result["city"] == "Seattle"


@pytest.mark.asyncio
async def test_weather_returns_safe_error_after_rate_limit_retries(monkeypatch):
    requests = []

    def respond(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(429, headers={"Retry-After": "0"})

    async def fake_sleep(delay: float) -> None:
        pass

    real_client = httpx.AsyncClient

    def mocked_client(*args, **kwargs):
        return real_client(*args, transport=httpx.MockTransport(respond), **kwargs)

    monkeypatch.setattr("src.server.tools.weather_tool.httpx.AsyncClient", mocked_client)
    monkeypatch.setattr("src.server.tools.weather_tool.asyncio.sleep", fake_sleep)

    with pytest.raises(ToolInputError, match="Weather service is rate-limited"):
        await get_current_weather("Seattle")

    assert len(requests) == 3


def test_math_evaluator_precision():
    assert calculate_expression("2 + 3 * (4 - 1) ** 2") == "29"