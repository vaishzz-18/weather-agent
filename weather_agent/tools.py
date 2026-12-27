"""Explicit allowlist and validation for model-requested tools."""
from dataclasses import dataclass, field
from time import perf_counter

from pydantic import ValidationError

from .schemas import ForecastArgs, WeatherArgs
from .weather_client import WeatherClient, WeatherError


@dataclass
class ToolRegistry:
    weather: WeatherClient
    trace: list[dict] = field(default_factory=list)
    results: list[dict] = field(default_factory=list)

    def execute(self, name: str, arguments: dict) -> dict:
        start = perf_counter()
        validated: dict = {}
        try:
            if name == "get_current_weather":
                validated = WeatherArgs.model_validate(arguments).model_dump()
                result = self.weather.current(**validated)
            elif name == "get_weather_forecast":
                validated = ForecastArgs.model_validate(arguments).model_dump()
                result = self.weather.forecast(**validated)
            else:
                result = {"status": "error", "code": "unknown_tool", "message": "Unknown tool."}
        except ValidationError:
            result = {"status": "error", "code": "invalid_arguments",
                      "message": "Invalid tool arguments. Check city, units and forecast days."}
        except WeatherError as exc:
            result = exc.result()
        except Exception:
            result = {"status": "error", "code": "tool_failure", "message": "Weather retrieval failed."}
        if result.get("status") == "ok":
            self.results.append(result)
        self.trace.append({
            "tool": name if name in ("get_current_weather", "get_weather_forecast") else "unknown",
            "arguments": validated, "success": result.get("status") == "ok",
            "duration_ms": round((perf_counter() - start) * 1000, 1),
            "location": result.get("location"),
            "summary": "Weather data retrieved" if result.get("status") == "ok" else result.get("code", "error"),
        })
        return result


def declarations() -> list[dict]:
    """JSON schemas used for native Gemini function declarations."""
    properties = {
        "city": {"type": "string", "description": "City name, optionally followed by a region."},
        "country": {"type": "string", "description": "Optional country name or two-letter code."},
        "units": {"type": "string", "enum": ["metric", "imperial"]},
    }
    return [
        {"name": "get_current_weather",
         "description": "Get current weather conditions for a city. Use for present observations.",
         "parameters_json_schema": {"type": "object", "properties": properties, "required": ["city"]}},
        {"name": "get_weather_forecast",
         "description": "Get daily forecasts starting today, up to seven days. Use for future weather, rain and umbrella advice.",
         "parameters_json_schema": {"type": "object", "properties": {
             **properties, "days": {"type": "integer", "minimum": 1, "maximum": 7,
                                    "description": "Number of days starting today, default 3."}},
             "required": ["city"]}},
    ]
