"""Open-Meteo geocoding and weather access."""
import time
import unicodedata
from typing import Any

import httpx
from pydantic import ValidationError

from .schemas import CurrentResponse, DailyResponse, Location, Units

SOURCE = "Open-Meteo"
WMO = {
    0: "Clear sky", 1: "Mainly clear", 2: "Partly cloudy", 3: "Overcast",
    45: "Fog", 48: "Depositing rime fog", 51: "Light drizzle", 53: "Drizzle",
    55: "Dense drizzle", 56: "Light freezing drizzle", 57: "Dense freezing drizzle",
    61: "Slight rain", 63: "Moderate rain", 65: "Heavy rain",
    66: "Light freezing rain", 67: "Heavy freezing rain", 71: "Slight snowfall",
    73: "Moderate snowfall", 75: "Heavy snowfall", 77: "Snow grains",
    80: "Slight rain showers", 81: "Moderate rain showers", 82: "Violent rain showers",
    85: "Slight snow showers", 86: "Heavy snow showers", 95: "Thunderstorm",
    96: "Thunderstorm with slight hail", 99: "Thunderstorm with heavy hail",
}


def weather_description(code: int | None) -> str | None:
    return WMO.get(code) if code is not None else None


def normalized_name(value: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", value.casefold())
                   if not unicodedata.combining(c))


class WeatherError(Exception):
    """An expected, user-safe service error."""

    def __init__(self, code: str, message: str, **details: Any):
        super().__init__(message)
        self.code, self.details = code, details

    def result(self) -> dict:
        return {"status": "error", "code": self.code, "message": str(self), **self.details}


class WeatherClient:
    def __init__(self, http: httpx.Client | None = None):
        self.http = http or httpx.Client(timeout=10.0)
        self._owns_http = http is None

    def close(self) -> None:
        if self._owns_http:
            self.http.close()

    def _get(self, url: str, params: dict) -> dict:
        for attempt in range(2):
            try:
                response = self.http.get(url, params=params)
                if response.status_code >= 500 and attempt == 0:
                    time.sleep(0.2)
                    continue
                if response.status_code == 429:
                    raise WeatherError("rate_limit", "Open-Meteo rate limit reached. Try again later.")
                response.raise_for_status()
                data = response.json()
                if not isinstance(data, dict):
                    raise ValueError("Expected an object")
                return data
            except httpx.TimeoutException:
                if attempt == 0:
                    time.sleep(0.2)
                    continue
                raise WeatherError("timeout", "Open-Meteo timed out. Try again later.") from None
            except httpx.HTTPError:
                raise WeatherError("http_error", "Could not reach Open-Meteo successfully.") from None
            except ValueError:
                raise WeatherError("invalid_response", "Open-Meteo returned an invalid response.") from None
        raise WeatherError("http_error", "Could not reach Open-Meteo successfully.")

    def resolve(self, city: str, country: str | None = None) -> Location:
        if not city or len(city.strip()) < 2:
            raise WeatherError("invalid_city", "Please provide a city name.")
        params: dict = {"name": city.strip(), "count": 10, "language": "en", "format": "json"}
        if country and len(country.strip()) == 2:
            params["countryCode"] = country.strip().upper()
        elif country:
            params["name"] = f"{city.strip()}, {country.strip()}"
        data = self._get("https://geocoding-api.open-meteo.com/v1/search", params)
        try:
            raw = data.get("results", [])
            if not isinstance(raw, list):
                raise ValueError
            matches = [Location.model_validate(item) for item in raw]
        except (ValidationError, ValueError):
            raise WeatherError("invalid_response", "Invalid geocoding response.") from None
        if country and len(country.strip()) != 2:
            matches = [m for m in matches if (m.country or "").casefold() == country.strip().casefold()]
        if not matches:
            raise WeatherError("not_found", "No matching city found. Check the city and country.")
        city_name = city.split(",", 1)[0].strip()
        exact = [m for m in matches if normalized_name(m.name) == normalized_name(city_name)]
        if exact:
            matches = exact
        # Prefer a clearly dominant city only when the known populations support it.
        matches.sort(key=lambda m: m.population or 0, reverse=True)
        known = [m.population for m in matches if m.population]
        dominant = len(known) >= 2 and known[0] >= 3 * known[1]
        if len(matches) > 1 and not dominant:
            raise WeatherError("ambiguous", "Please specify the city’s country or region.",
                               matches=[m.model_dump(exclude={"population"}) for m in matches[:5]])
        return matches[0]

    def _params(self, location: Location, units: Units) -> dict:
        if units not in ("metric", "imperial"):
            raise WeatherError("invalid_units", "Units must be metric or imperial.")
        return {"latitude": location.latitude, "longitude": location.longitude,
                "timezone": "auto", "temperature_unit": "fahrenheit" if units == "imperial" else "celsius",
                "wind_speed_unit": "mph" if units == "imperial" else "kmh",
                "precipitation_unit": "inch" if units == "imperial" else "mm"}

    def current(self, city: str, country: str | None = None, units: Units = "metric") -> dict:
        location = self.resolve(city, country)
        params = self._params(location, units)
        params["current"] = ("temperature_2m,apparent_temperature,relative_humidity_2m,"
                             "weather_code,wind_speed_10m,precipitation")
        data = self._get("https://api.open-meteo.com/v1/forecast", params)
        try:
            parsed = CurrentResponse.model_validate(data)
        except ValidationError:
            raise WeatherError("invalid_response", "Invalid current weather response.") from None
        result = parsed.model_dump()
        result["current"]["condition"] = weather_description(parsed.current.weather_code)
        return {"status": "ok", "source": SOURCE, "location": location.model_dump(), **result}

    def forecast(self, city: str, days: int = 3, country: str | None = None,
                 units: Units = "metric") -> dict:
        if type(days) is not int or not 1 <= days <= 7:
            raise WeatherError("invalid_days", "Forecast days must be between 1 and 7.")
        location = self.resolve(city, country)
        params = self._params(location, units)
        params.update(daily="temperature_2m_min,temperature_2m_max,weather_code,"
                            "precipitation_probability_max,wind_speed_10m_max", forecast_days=days)
        data = self._get("https://api.open-meteo.com/v1/forecast", params)
        try:
            parsed = DailyResponse.model_validate(data)
        except ValidationError:
            raise WeatherError("invalid_response", "Invalid forecast response.") from None
        result = parsed.model_dump()
        result["daily"]["conditions"] = [weather_description(c) for c in parsed.daily.weather_code]
        return {"status": "ok", "source": SOURCE, "location": location.model_dump(), **result}
