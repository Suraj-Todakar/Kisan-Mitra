from fastapi import APIRouter, Query, Request

from backend.core.limiter import limiter
from backend.schemas.external import MarketResponse
from backend.services.market_service import get_market_prices

router = APIRouter(prefix="/market", tags=["Market Prices"])


@router.get("", response_model=MarketResponse)
@limiter.limit("30/minute")
async def market_prices_endpoint(
    request: Request,
    crop: str = Query(default="Tomato", min_length=2, max_length=80),
    state: str = Query(default="Karnataka", min_length=2, max_length=80),
) -> MarketResponse:
    """Get Agmarknet mandi prices and 7-day trend chart data."""
    return await get_market_prices(crop=crop, state=state)
