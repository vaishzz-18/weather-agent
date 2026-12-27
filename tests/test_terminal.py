from io import StringIO

from rich.console import Console

from weather_agent.terminal import measurement, show_trace, show_weather


def test_current_card_on_narrow_terminal():
    output = StringIO()
    console = Console(file=output, width=55, color_system=None)
    show_weather(console, {
        "location": {"name": "Dharwad", "country": "India"},
        "source": "Open-Meteo",
        "current": {"time": "2025-01-01T12:00", "condition": "Clear sky",
                    "temperature_2m": 22.5, "wind_speed_10m": 6.6},
        "current_units": {"temperature_2m": "°C", "wind_speed_10m": "km/h"},
    })
    text = output.getvalue()
    assert "Dharwad" in text and "6.6 km/h" in text
    assert "Unavailable" in text
    assert '"wind_speed_10m"' not in text


def test_trace_is_readable():
    output = StringIO()
    show_trace(Console(file=output, width=90, color_system=None), [{
        "tool": "get_current_weather", "location": {"name": "Dharwad"},
        "success": True, "duration_ms": 123.4, "summary": "Weather data retrieved",
    }])
    assert "Current weather" in output.getvalue()
    assert "123.4 ms" in output.getvalue()
    assert measurement(None, "°C") == "Unavailable"
