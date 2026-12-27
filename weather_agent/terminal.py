"""Readable Rich presentations for the command-line interface."""
from datetime import datetime

from rich import box
from rich.console import Console, Group
from rich.panel import Panel
from rich.table import Table
from rich.text import Text


def location_name(location: dict) -> str:
    return ", ".join(str(location[key]) for key in ("name", "admin1", "country")
                     if location.get(key))


def measurement(value, unit: str | None = None) -> str:
    if value is None:
        return "Unavailable"
    number = f"{value:g}" if isinstance(value, (int, float)) else str(value)
    return f"{number} {unit or ''}".strip()


def local_time(value: str | None) -> str:
    if not value:
        return "Time unavailable"
    try:
        return datetime.fromisoformat(value).strftime("%d %b %Y, %H:%M")
    except ValueError:
        return value


def show_weather(console: Console, result: dict) -> None:
    """Show only measurements returned by the weather service."""
    place = location_name(result.get("location") or {}) or "Weather"
    source = result.get("source", "Source unavailable")
    if "current" in result:
        current, units = result["current"], result.get("current_units") or {}
        heading = Text(current.get("condition") or "Condition unavailable", style="bold cyan")
        detail = Text(f"Local time  {local_time(current.get('time'))}", style="dim")
        metrics = Table(box=None, show_header=False, expand=True, padding=(0, 1))
        metrics.add_column(style="dim", no_wrap=True)
        metrics.add_column(ratio=1)
        compact = console.width < 75
        if not compact:
            metrics.add_column(style="dim", no_wrap=True)
            metrics.add_column(ratio=1)
        for left, right in (
            (("Temperature", "temperature_2m"), ("Feels like", "apparent_temperature")),
            (("Humidity", "relative_humidity_2m"), ("Wind", "wind_speed_10m")),
        ):
            left_value = Text(measurement(current.get(left[1]), units.get(left[1])), "bold")
            right_value = Text(measurement(current.get(right[1]), units.get(right[1])), "bold")
            if compact:
                metrics.add_row(left[0], left_value)
                metrics.add_row(right[0], right_value)
            else:
                metrics.add_row(left[0], left_value, right[0], right_value)
        if current.get("precipitation") is not None:
            row = ["Precipitation", Text(measurement(current["precipitation"],
                                         units.get("precipitation")), "bold")]
            metrics.add_row(*row, *([] if compact else ["", ""]))
        body = Group(heading, detail, metrics, Text(f"Source  {source}", style="dim"))
    elif "daily" in result:
        daily, units = result["daily"], result.get("daily_units") or {}
        def item(key, index):
            values = daily.get(key) or []
            return values[index] if index < len(values) else None
        table = Table(box=box.SIMPLE, expand=True, padding=(0, 1))
        for label in ("Date", "Conditions", "Low", "High", "Rain"):
            table.add_column(label, overflow="fold")
        for i, date in enumerate(daily.get("time") or []):
            table.add_row(Text(str(date)), Text(item("conditions", i) or "Unavailable"),
                          Text(measurement(item("temperature_2m_min", i), units.get("temperature_2m_min"))),
                          Text(measurement(item("temperature_2m_max", i), units.get("temperature_2m_max"))),
                          Text(measurement(item("precipitation_probability_max", i),
                                           units.get("precipitation_probability_max"))))
        body = Group(Text("Daily forecast · local dates", style="cyan"), table,
                     Text(f"Source  {source}", style="dim"))
    else:
        return
    console.print(Panel(body, title=Text(place, style="bold"), title_align="left",
                        border_style="cyan", box=box.ROUNDED, padding=(1, 2)))


def show_trace(console: Console, events: list[dict]) -> None:
    """Show optional execution details without dumping JSON."""
    if not events:
        console.print("[dim]No weather tools were called.[/dim]")
        return
    table = Table(title="Tool activity", title_style="bold cyan", box=box.SIMPLE,
                  title_justify="left", expand=True)
    for label in ("Tool", "Location", "Status", "Time"):
        table.add_column(label, overflow="fold")
    names = {"get_current_weather": "Current weather", "get_weather_forecast": "Forecast"}
    for event in events:
        location = location_name(event.get("location") or {})
        location = location or (event.get("arguments") or {}).get("city") or "—"
        status = Text("Success" if event["success"] else event["summary"],
                      style="green" if event["success"] else "red")
        table.add_row(Text(names.get(event["tool"], "Unknown tool")), Text(location),
                      status, Text(f'{event["duration_ms"]:.1f} ms', style="dim"))
    console.print(table)
