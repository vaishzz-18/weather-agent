"""Validated tool inputs and weather result records."""
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

Units = Literal["metric", "imperial"]


class WeatherArgs(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    city: str = Field(min_length=2, max_length=100)
    country: str | None = Field(default=None, min_length=2, max_length=80)
    units: Units = "metric"


class ForecastArgs(WeatherArgs):
    days: int = Field(default=3, ge=1, le=7, strict=True)


class Location(BaseModel):
    name: str
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    country: str | None = None
    country_code: str | None = None
    admin1: str | None = None
    timezone: str | None = None
    population: int | None = None


class Current(BaseModel):
    time: str
    temperature_2m: float | None = None
    apparent_temperature: float | None = None
    relative_humidity_2m: float | None = None
    weather_code: int | None = None
    wind_speed_10m: float | None = None
    precipitation: float | None = None


class Daily(BaseModel):
    time: list[str]
    temperature_2m_min: list[float | None] = Field(default_factory=list)
    temperature_2m_max: list[float | None] = Field(default_factory=list)
    weather_code: list[int | None] = Field(default_factory=list)
    precipitation_probability_max: list[float | None] = Field(default_factory=list)
    wind_speed_10m_max: list[float | None] = Field(default_factory=list)


class CurrentResponse(BaseModel):
    current: Current
    current_units: dict[str, str] = Field(default_factory=dict)
    timezone: str | None = None


class DailyResponse(BaseModel):
    daily: Daily
    daily_units: dict[str, str] = Field(default_factory=dict)
    timezone: str | None = None
