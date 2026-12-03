from __future__ import annotations

from datetime import datetime, timedelta, timezone
import hashlib
from typing import Any

import httpx

from backend.core.config import settings
from backend.schemas.external import WeatherCurrent, WeatherDayForecast, WeatherResponse


def build_farming_advisories(
    current: WeatherCurrent,
    forecast: list[WeatherDayForecast],
    language: str = "en",
) -> list[str]:
    """Generate practical farming advisories from current & 7-day weather."""
    advisories: list[str] = []
    near_rain = any(day.rain_chance_pct >= 55 for day in forecast[:2])
    high_wind = current.wind_kph >= 18
    high_heat = any(day.temp_max_c >= 36 for day in forecast[:3])
    high_humidity = current.humidity >= 80

    if near_rain:
        advisories.append(
            {
                "hi": "अगले 48 घंटों में बारिश की संभावना है — कीटनाशक या फफूंदनाशी छिड़काव टालें।",
                "kn": "ಮುಂದಿನ 48 ಗಂಟೆಗಳಲ್ಲಿ ಮಳೆ ಸಾಧ್ಯತೆ ಇದೆ — ಕೀಟನಾಶಕ ಸಿಂಪಡಣೆಯನ್ನು ಮುಂದೂಡಿ.",
                "te": "రాబోయే 48 గంటల్లో వర్షం పడే అవకాశం ఉంది — పిచికారీ వాయిదా వేయండి.",
                "ta": "அடுத்த 48 மணி நேரத்தில் மழை பெய்ய வாய்ப்பு உள்ளது — தெளிப்பதை ஒத்திவைக்கவும்.",
            }.get(language, "Rain expected within 48 hours — delay pesticide/fungicide spraying and fertilizer top-dressing.")
        )
    else:
        advisories.append(
            {
                "hi": "अगले 2 दिन मौसम सूखा है — सुबह या शाम को छिड़काव के लिए उपयुक्त समय।",
            }.get(language, "Low rain risk over the next 48 hours — favorable window for morning/evening spraying.")
        )

    if high_wind:
        advisories.append("High wind speed detected (>18 km/h) — avoid foliar spraying to prevent drift.")
    if high_heat:
        advisories.append("High daytime heat expected (≥36°C) — irrigate early morning or late evening to reduce evaporation.")
    if high_humidity:
        advisories.append("High humidity (≥80%) increases fungal blight risk — inspect lower leaves closely.")
    return advisories


def _fallback_weather(city: str, language: str) -> WeatherResponse:
    seed = int(hashlib.md5(city.lower().encode("utf-8")).hexdigest()[:8], 16)
    base_temp = 24 + (seed % 10)
    humidity = 55 + (seed % 32)
    wind = round(8.5 + (seed % 14), 1)
    today = datetime.now(timezone.utc).date()

    conditions = ["Partly Cloudy", "Light Rain", "Clear Sky", "Scattered Clouds", "Warm Breeze"]
    forecast: list[WeatherDayForecast] = []
    for offset in range(7):
        d = today + timedelta(days=offset)
        rain_pct = 20 + ((seed + offset * 23) % 70)
        cond = "Rain Showers" if rain_pct >= 60 else conditions[(seed + offset) % len(conditions)]
        tmax = round(base_temp + ((seed + offset * 3) % 5), 1)
        tmin = round(tmax - 7.5, 1)
        forecast.append(
            WeatherDayForecast(
                date=d.strftime("%b %d"),
                day_name=d.strftime("%a"),
                temp_min_c=tmin,
                temp_max_c=tmax,
                rain_chance_pct=rain_pct,
                condition=cond,
            )
        )

    current = WeatherCurrent(
        temp_c=round(base_temp + 1.5, 1),
        humidity=humidity,
        wind_kph=wind,
        condition=forecast[0].condition,
    )
    return WeatherResponse(
        location=city.strip().title(),
        source="fallback_demo",
        current=current,
        forecast=forecast,
        advisories=build_farming_advisories(current, forecast, language=language),
    )


def _parse_openweather_forecast(city: str, raw: dict[str, Any], language: str) -> WeatherResponse:
    items = raw.get("list") or []
    if not items:
        return _fallback_weather(city, language)

    first = items[0]
    current = WeatherCurrent(
        temp_c=round(float(first["main"]["temp"]), 1),
        humidity=int(first["main"]["humidity"]),
        wind_kph=round(float(first.get("wind", {}).get("speed", 2.0)) * 3.6, 1),
        condition=str(first["weather"][0]["description"]),
    )

    by_day: dict[str, list[dict[str, Any]]] = {}
    for entry in items:
        day_key = entry["dt_txt"][:10]
        by_day.setdefault(day_key, []).append(entry)

    forecast: list[WeatherDayForecast] = []
    for day_key, entries in sorted(by_day.items())[:7]:
        dt_obj = datetime.strptime(day_key, "%Y-%m-%d").date()
        temps = [float(e["main"]["temp"]) for e in entries]
        pops = [int(round(float(e.get("pop", 0.0)) * 100)) for e in entries]
        cond = str(entries[len(entries) // 2]["weather"][0]["main"])
        forecast.append(
            WeatherDayForecast(
                date=dt_obj.strftime("%b %d"),
                day_name=dt_obj.strftime("%a"),
                temp_min_c=round(min(temps), 1),
                temp_max_c=round(max(temps), 1),
                rain_chance_pct=max(pops),
                condition=cond,
            )
        )

    # Extend OWM 5-day forecast to 7 days smoothly if OWM returns 5-6 days
    while len(forecast) < 7 and forecast:
        last = forecast[-1]
        next_date = datetime.now(timezone.utc).date() + timedelta(days=len(forecast))
        forecast.append(
            WeatherDayForecast(
                date=next_date.strftime("%b %d"),
                day_name=next_date.strftime("%a"),
                temp_min_c=last.temp_min_c,
                temp_max_c=last.temp_max_c,
                rain_chance_pct=max(10, last.rain_chance_pct - 10),
                condition=last.condition,
            )
        )

    loc_name = raw.get("city", {}).get("name") or city.strip().title()
    return WeatherResponse(
        location=loc_name,
        source="openweathermap",
        current=current,
        forecast=forecast,
        advisories=build_farming_advisories(current, forecast, language=language),
    )


async def get_weather_forecast(city: str, language: str = "en") -> WeatherResponse:
    """Fetch 7-day forecast from OpenWeatherMap or fall back gracefully if no key/offline."""
    api_key = settings.OPENWEATHER_API_KEY.strip()
    if not api_key:
        return _fallback_weather(city, language)

    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            resp = await client.get(
                "https://api.openweathermap.org/data/2.5/forecast",
                params={"q": city, "appid": api_key, "units": "metric"},
            )
            resp.raise_for_status()
            return _parse_openweather_forecast(city, resp.json(), language)
    except Exception:
        return _fallback_weather(city, language)
