"""Async Open-Meteo weather client."""

import asyncio
import json
import math
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime

import httpx

from src.server.tools.errors import ToolInputError

GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
TIMEOUT_SECONDS = 10.0
MAX_RATE_LIMIT_RETRIES = 2
MAX_RETRY_DELAY_SECONDS = 2.0
RETRY_BACKOFF_SECONDS = 0.25
US_UNITS = {"temperature_unit": "fahrenheit", "wind_speed_unit": "mph", "precipitation_unit": "inch"}
UNIT_LABELS = {"mp/h": "mph"}

WMO_CODES = {
    0: "Clear sky",
    1: "Mainly clear",
    2: "Partly cloudy",
    3: "Overcast",
    45: "Fog",
    48: "Depositing rime fog",
    51: "Light drizzle",
    53: "Moderate drizzle",
    55: "Dense drizzle",
    56: "Light freezing drizzle",
    57: "Dense freezing drizzle",
    61: "Slight rain",
    63: "Moderate rain",
    65: "Heavy rain",
    66: "Light freezing rain",
    67: "Heavy freezing rain",
    71: "Slight snow",
    73: "Moderate snow",
    75: "Heavy snow",
    77: "Snow grains",
    80: "Slight rain showers",
    81: "Moderate rain showers",
    82: "Violent rain showers",
    85: "Slight snow showers",
    86: "Heavy snow showers",
    95: "Thunderstorm",
    96: "Thunderstorm with slight hail",
    99: "Thunderstorm with heavy hail",
}


def _retry_delay(retry_after: str | None, retry_index: int) -> float:
    """Return a bounded Retry-After delay, or a short exponential fallback."""
    fallback = RETRY_BACKOFF_SECONDS * (2**retry_index)
    if not retry_after:
        return min(fallback, MAX_RETRY_DELAY_SECONDS)

    try:
        delay = float(retry_after)
        if not math.isfinite(delay):
            raise ValueError
    except ValueError:
        try:
            retry_at = parsedate_to_datetime(retry_after)
            if retry_at.tzinfo is None:
                retry_at = retry_at.replace(tzinfo=UTC)
            delay = (retry_at - datetime.now(UTC)).total_seconds()
        except (TypeError, ValueError, OverflowError):
            delay = fallback
    return min(max(delay, 0.0), MAX_RETRY_DELAY_SECONDS)


async def _get(
    client: httpx.AsyncClient, url: str, params: dict[str, object]
) -> httpx.Response:
    """GET a weather endpoint, retrying boundedly when it rate-limits us."""
    for retry_index in range(MAX_RATE_LIMIT_RETRIES + 1):
        response = await client.get(url, params=params)
        if response.status_code != 429:
            response.raise_for_status()
            return response
        if retry_index == MAX_RATE_LIMIT_RETRIES:
            raise ToolInputError("Weather service is rate-limited. Try again shortly.")
        await asyncio.sleep(
            _retry_delay(response.headers.get("Retry-After"), retry_index)
        )
    raise AssertionError("unreachable")


async def get_current_weather(city: str) -> str:
    """Look up a city via Open-Meteo geocoding, then fetch its current weather.

    Returns a JSON string with temperature, conditions, precipitation, and wind speed.
    """
    async with httpx.AsyncClient(timeout=TIMEOUT_SECONDS) as client:
        geo = await _get(client, GEOCODING_URL, {"name": city, "count": "1"})
        results = geo.json().get("results")
        if not results:
            raise ToolInputError(f"City not found: {city}")
        place = results[0]

        forecast = await _get(
            client,
            FORECAST_URL,
            params={
                "latitude": place["latitude"],
                "longitude": place["longitude"],
                "current": "temperature_2m,precipitation,weather_code,wind_speed_10m",
                "timezone": "auto",
                **US_UNITS,
            },
        )
        forecast.raise_for_status()
        data = forecast.json()

    current = data["current"]
    units = {key: UNIT_LABELS.get(label, label) for key, label in data["current_units"].items()}
    return json.dumps(
        {
            "city": place["name"],
            "country": place.get("country_code"),
            "time": current["time"],
            "temperature": f"{current['temperature_2m']} {units['temperature_2m']}",
            "conditions": WMO_CODES.get(current["weather_code"], f"WMO code {current['weather_code']}"),
            "precipitation": f"{current['precipitation']} {units['precipitation']}",
            "wind_speed": f"{current['wind_speed_10m']} {units['wind_speed_10m']}",
        }
    )
