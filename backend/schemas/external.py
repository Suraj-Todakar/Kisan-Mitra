from pydantic import BaseModel


class WeatherCurrent(BaseModel):
    temp_c: float
    humidity: int
    wind_kph: float
    condition: str


class WeatherDayForecast(BaseModel):
    date: str
    day_name: str
    temp_min_c: float
    temp_max_c: float
    rain_chance_pct: int
    condition: str


class WeatherResponse(BaseModel):
    location: str
    source: str
    current: WeatherCurrent
    forecast: list[WeatherDayForecast]
    advisories: list[str]


class MarketRecord(BaseModel):
    market: str
    district: str
    state: str
    commodity: str
    min_price: float
    max_price: float
    modal_price: float
    arrival_date: str


class MarketTrendPoint(BaseModel):
    date: str
    modal_price: float


class MarketResponse(BaseModel):
    crop: str
    state: str
    source: str
    records: list[MarketRecord]
    trend: list[MarketTrendPoint]
