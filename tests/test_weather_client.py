"""Deterministic Open-Meteo contract tests using HTTPX's mock transport."""
import httpx
import pytest

from weather_agent.weather_client import WeatherClient, WeatherError, weather_description

CITY = {"name": "Test City", "latitude": 12.0, "longitude": 77.0,
        "country": "India", "country_code": "IN", "timezone": "Asia/Kolkata", "population": 1000}
CURRENT = {"current": {"time": "2025-01-01T12:00", "temperature_2m": 25,
                       "weather_code": 2}, "current_units": {"temperature_2m": "°C"}}
DAILY = {"daily": {"time": ["2025-01-01"], "temperature_2m_min": [20],
                    "temperature_2m_max": [30], "weather_code": [61],
                    "precipitation_probability_max": [70]}, "daily_units": {}}


def make_client(handler):
    return WeatherClient(httpx.Client(transport=httpx.MockTransport(handler)))


def test_current_and_units():
    def handler(request):
        if "geocoding" in request.url.host:
            assert request.url.params["countryCode"] == "IN"
            return httpx.Response(200, json={"results": [CITY]})
        assert request.url.params["temperature_unit"] == "fahrenheit"
        assert request.url.params["wind_speed_unit"] == "mph"
        assert request.url.params["precipitation_unit"] == "inch"
        assert request.url.params["timezone"] == "auto"
        return httpx.Response(200, json={**CURRENT, "current_units": {"temperature_2m": "°F"}})
    result = make_client(handler).current("Test City", country="IN", units="imperial")
    assert result["location"]["country"] == "India"
    assert result["current"]["condition"] == "Partly cloudy"
    assert result["current"]["apparent_temperature"] is None
    assert result["current_units"]["temperature_2m"] == "°F"


def test_forecast():
    def handler(request):
        if "geocoding" in request.url.host:
            return httpx.Response(200, json={"results": [CITY]})
        assert request.url.params["forecast_days"] == "2"
        return httpx.Response(200, json=DAILY)
    result = make_client(handler).forecast("Test City", days=2)
    assert result["daily"]["conditions"] == ["Slight rain"]
    assert result["daily"]["precipitation_probability_max"] == [70]


@pytest.mark.parametrize("matches,code", [
    ([], "not_found"),
    ([CITY, {**CITY, "country": "Other", "population": 900}], "ambiguous"),
    ([{"name": "broken"}], "invalid_response"),
])
def test_geocoding_errors(matches, code):
    client = make_client(lambda _: httpx.Response(200, json={"results": matches}))
    with pytest.raises(WeatherError) as exc:
        client.resolve("Test City")
    assert exc.value.code == code
    if code == "ambiguous":
        assert len(exc.value.result()["matches"]) == 2


def test_timeout_bounded():
    attempts = []
    def handler(request):
        attempts.append(1)
        raise httpx.ReadTimeout("timeout", request=request)
    with pytest.raises(WeatherError, match="timed out"):
        make_client(handler).resolve("Test City")
    assert len(attempts) == 2


@pytest.mark.parametrize("response,code", [
    (httpx.Response(400), "http_error"), (httpx.Response(429), "rate_limit"),
    (httpx.Response(200, text="not json"), "invalid_response"),
    (httpx.Response(200, json=[]), "invalid_response"),
])
def test_http_errors(response, code):
    with pytest.raises(WeatherError) as exc:
        make_client(lambda _: response).resolve("Test City")
    assert exc.value.code == code


def test_missing_current_fields():
    def handler(request):
        return httpx.Response(200, json={"results": [CITY]} if "geocoding" in request.url.host else {})
    with pytest.raises(WeatherError) as exc:
        make_client(handler).current("Test City")
    assert exc.value.code == "invalid_response"


def test_input_and_codes():
    client = make_client(lambda _: pytest.fail("Unexpected HTTP"))
    with pytest.raises(WeatherError):
        client.resolve(" ")
    with pytest.raises(WeatherError):
        client.forecast("Test City", days=8)
    assert weather_description(95) == "Thunderstorm"
    assert weather_description(None) is None
    assert weather_description(999) is None
