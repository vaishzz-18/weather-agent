"""Opt-in tests that make real external requests."""
import os

import pytest

from weather_agent.agent import WeatherAgent
from weather_agent.config import Settings
from weather_agent.tools import ToolRegistry
from weather_agent.weather_client import WeatherClient

pytestmark = pytest.mark.live


@pytest.mark.skipif(os.getenv("RUN_LIVE_WEATHER") != "1", reason="Live weather disabled")
def test_open_meteo():
    weather = WeatherClient()
    try:
        assert weather.current("Hyderabad", country="IN")["status"] == "ok"
        assert weather.forecast("Bengaluru", days=2, country="IN")["daily"]["time"]
    finally:
        weather.close()


@pytest.mark.skipif(os.getenv("RUN_LIVE_GEMINI") != "1", reason="Live Gemini disabled")
def test_gemini_end_to_end():
    weather = WeatherClient()
    try:
        agent = WeatherAgent.create(Settings.load(), ToolRegistry(weather))
        assert agent.ask("What is the current weather in Hyderabad, India?")
        assert any(event["tool"] == "get_current_weather" and event["success"]
                   for event in agent.tools.trace)
    finally:
        weather.close()
