"""Async Open-Meteo weather client."""

import json

import httpx

from src.server.tools.errors import ToolInputError

GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
TIMEOUT_SECONDS = 10.0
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


async def get_current_weather(city: str) -> str:
    """Look up a city via Open-Meteo geocoding, then fetch its current weather.

    Returns a JSON string with temperature, conditions, precipitation, and wind speed.
    """
    async with httpx.AsyncClient(timeout=TIMEOUT_SECONDS) as client:
        geo = await client.get(GEOCODING_URL, params={"name": city, "count": 1})
        geo.raise_for_status()
        results = geo.json().get("results")
        if not results:
            raise ToolInputError(f"City not found: {city}")
        place = results[0]

        forecast = await client.get(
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
