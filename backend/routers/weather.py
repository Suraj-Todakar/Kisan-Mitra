from fastapi import APIRouter, Query, Request

from backend.core.limiter import limiter
from backend.schemas.external import WeatherResponse
from backend.schemas.predictions import SupportedLanguage
from backend.services.weather_service import get_weather_forecast

router = APIRouter(prefix="/weather", tags=["Weather"])


@router.get("", response_model=WeatherResponse)
@limiter.limit("30/minute")
async def weather_forecast_endpoint(
    request: Request,
    city: str = Query(default="Mandya", min_length=2, max_length=100),
    language: SupportedLanguage = Query(default="en"),
) -> WeatherResponse:
    """Get 7-day weather forecast and actionable farming advisories."""
    return await get_weather_forecast(city=city, language=language)
