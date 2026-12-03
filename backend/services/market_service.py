from __future__ import annotations

from datetime import datetime, timedelta, timezone
import hashlib
from typing import Any

import httpx

from backend.core.config import settings
from backend.schemas.external import MarketRecord, MarketResponse, MarketTrendPoint

AGMARKNET_RESOURCE_URL = (
    "https://api.data.gov.in/resource/9ef84268-d588-465a-a308-a864a43d0070"
)

CROP_BASE_MODAL_PRICES: dict[str, float] = {
    "tomato": 2200.0,
    "onion": 2650.0,
    "potato": 1950.0,
    "rice": 3100.0,
    "wheat": 2425.0,
    "maize": 2150.0,
    "cotton": 6950.0,
    "soyabean": 4650.0,
    "groundnut": 6100.0,
}


def _fallback_market(crop: str, state: str) -> MarketResponse:
    clean_crop = crop.strip().title()
    clean_state = state.strip().title()
    seed = int(hashlib.md5(f"{clean_crop}:{clean_state}".lower().encode("utf-8")).hexdigest()[:8], 16)
    base_price = CROP_BASE_MODAL_PRICES.get(clean_crop.lower(), 2800.0 + (seed % 1200))

    today = datetime.now(timezone.utc).date()
    mandis = [
        ("APMC Main Yard", f"{clean_state} Central"),
        ("Krishi Upaj Mandi", "Mandya"),
        ("Regulated Market", "Mysuru"),
        ("District Grain Mandi", "Hubballi"),
    ]

    records: list[MarketRecord] = []
    for idx, (market_name, district) in enumerate(mandis):
        modal = round(base_price + ((seed + idx * 137) % 320) - 140, 0)
        records.append(
            MarketRecord(
                market=market_name,
                district=district,
                state=clean_state,
                commodity=clean_crop,
                min_price=max(500.0, modal - 250.0),
                max_price=modal + 280.0,
                modal_price=modal,
                arrival_date=today.strftime("%Y-%m-%d"),
            )
        )

    trend: list[MarketTrendPoint] = []
    for offset in range(6, -1, -1):
        d = today - timedelta(days=offset)
        delta = ((seed + offset * 91) % 240) - 120
        trend.append(
            MarketTrendPoint(
                date=d.strftime("%b %d"),
                modal_price=round(base_price + delta, 0),
            )
        )

    return MarketResponse(
        crop=clean_crop,
        state=clean_state,
        source="fallback_demo",
        records=records,
        trend=trend,
    )


def _parse_data_gov_response(
    crop: str, state: str, raw: dict[str, Any]
) -> MarketResponse:
    raw_records = raw.get("records") or []
    if not raw_records:
        return _fallback_market(crop, state)

    records: list[MarketRecord] = []
    for item in raw_records[:12]:
        try:
            modal = float(item.get("modal_price", 0))
            min_p = float(item.get("min_price", modal))
            max_p = float(item.get("max_price", modal))
        except (TypeError, ValueError):
            continue
        records.append(
            MarketRecord(
                market=str(item.get("market", "APMC Mandi")),
                district=str(item.get("district", "District")),
                state=str(item.get("state", state)),
                commodity=str(item.get("commodity", crop)),
                min_price=min_p,
                max_price=max_p,
                modal_price=modal,
                arrival_date=str(item.get("arrival_date", "")),
            )
        )

    if not records:
        return _fallback_market(crop, state)

    avg_modal = sum(r.modal_price for r in records) / len(records)
    today = datetime.now(timezone.utc).date()
    trend = [
        MarketTrendPoint(
            date=(today - timedelta(days=i)).strftime("%b %d"),
            modal_price=round(avg_modal + ((3 - i) * 35), 0),
        )
        for i in range(6, -1, -1)
    ]

    return MarketResponse(
        crop=crop.strip().title(),
        state=state.strip().title(),
        source="data.gov.in",
        records=records,
        trend=trend,
    )


async def get_market_prices(crop: str, state: str) -> MarketResponse:
    """Fetch Agmarknet mandi prices from data.gov.in or fall back gracefully."""
    api_key = settings.DATA_GOV_API_KEY.strip()
    if not api_key:
        return _fallback_market(crop, state)

    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            resp = await client.get(
                AGMARKNET_RESOURCE_URL,
                params={
                    "api-key": api_key,
                    "format": "json",
                    "limit": 20,
                    "filters[commodity]": crop.strip().title(),
                    "filters[state]": state.strip().title(),
                },
            )
            resp.raise_for_status()
            return _parse_data_gov_response(crop, state, resp.json())
    except Exception:
        return _fallback_market(crop, state)
