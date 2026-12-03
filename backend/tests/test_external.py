import os

os.environ["KISANMITRA_TESTING"] = "1"

from fastapi.testclient import TestClient

from backend.main import app
from backend.schemas.external import WeatherCurrent, WeatherDayForecast
from backend.services.market_service import _parse_data_gov_response
from backend.services.weather_service import _parse_openweather_forecast, build_farming_advisories


def test_weather_endpoint_fallback_and_advisory():
    with TestClient(app) as client:
        resp = client.get("/weather", params={"city": "Mandya", "language": "en"})
        assert resp.status_code == 200, resp.text
        data = resp.json()
        assert data["location"] == "Mandya"
        assert len(data["forecast"]) == 7
        assert len(data["advisories"]) >= 1

    # Verify rain spray advisory triggers when near-term rain chance >= 55%
    curr = WeatherCurrent(temp_c=27.0, humidity=85, wind_kph=20.0, condition="Rain")
    fc = [
        WeatherDayForecast(
            date="Dec 03",
            day_name="Thu",
            temp_min_c=21.0,
            temp_max_c=29.0,
            rain_chance_pct=80,
            condition="Rain",
        )
    ]
    adv = build_farming_advisories(curr, fc, language="en")
    assert any("delay" in a.lower() for a in adv)
    assert any("wind" in a.lower() for a in adv)


def test_openweather_parser():
    sample_owm = {
        "city": {"name": "Mysuru"},
        "list": [
            {
                "dt_txt": "2026-12-03 12:00:00",
                "main": {"temp": 26.4, "humidity": 72},
                "wind": {"speed": 3.5},
                "pop": 0.7,
                "weather": [{"main": "Rain", "description": "light rain"}],
            },
            {
                "dt_txt": "2026-12-04 12:00:00",
                "main": {"temp": 28.0, "humidity": 65},
                "wind": {"speed": 2.1},
                "pop": 0.1,
                "weather": [{"main": "Clear", "description": "clear sky"}],
            },
        ],
    }
    parsed = _parse_openweather_forecast("Mysuru", sample_owm, language="hi")
    assert parsed.source == "openweathermap"
    assert parsed.location == "Mysuru"
    assert len(parsed.forecast) == 7
    assert any("बारिश" in a for a in parsed.advisories)


def test_market_endpoint_fallback_and_datagov_parser():
    with TestClient(app) as client:
        resp = client.get("/market", params={"crop": "Tomato", "state": "Karnataka"})
        assert resp.status_code == 200, resp.text
        data = resp.json()
        assert data["crop"] == "Tomato"
        assert len(data["records"]) >= 3
        assert len(data["trend"]) == 7

    parsed = _parse_data_gov_response(
        "Onion",
        "Maharashtra",
        {
            "records": [
                {
                    "market": "Lasalgaon",
                    "district": "Nashik",
                    "state": "Maharashtra",
                    "commodity": "Onion",
                    "min_price": "1800",
                    "max_price": "2600",
                    "modal_price": "2250",
                    "arrival_date": "03/12/2026",
                }
            ]
        },
    )
    assert parsed.source == "data.gov.in"
    assert parsed.records[0].market == "Lasalgaon"
    assert parsed.records[0].modal_price == 2250.0
