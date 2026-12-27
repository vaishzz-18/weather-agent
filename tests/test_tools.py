from unittest.mock import Mock

from weather_agent.tools import ToolRegistry
from weather_agent.weather_client import WeatherError


def test_valid_execution_and_trace():
    weather = Mock()
    weather.current.return_value = {"status": "ok", "location": {"name": "Test City"}}
    tools = ToolRegistry(weather)
    result = tools.execute("get_current_weather", {"city": " Test City "})
    weather.current.assert_called_once_with(city="Test City", country=None, units="metric")
    assert result["status"] == "ok"
    assert tools.trace[0]["success"] is True
    assert tools.trace[0]["duration_ms"] >= 0
    assert tools.trace[0]["location"]["name"] == "Test City"


def test_reject_invalid_and_unknown():
    weather = Mock()
    tools = ToolRegistry(weather)
    assert tools.execute("get_weather_forecast", {"city": "Paris", "days": 8})["code"] == "invalid_arguments"
    assert tools.execute("get_current_weather", {"city": ""})["code"] == "invalid_arguments"
    assert tools.execute("other", {})["code"] == "unknown_tool"
    assert not weather.mock_calls
    assert all(not event["success"] for event in tools.trace)


def test_service_failure_is_structured():
    weather = Mock()
    weather.forecast.side_effect = WeatherError("timeout", "Timed out.")
    tools = ToolRegistry(weather)
    assert tools.execute("get_weather_forecast", {"city": "Paris", "days": 2})["code"] == "timeout"
    assert tools.trace[0]["summary"] == "timeout"
