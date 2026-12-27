"""Interactive and single-question command line interface."""
import argparse
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from .agent import AgentError, WeatherAgent
from .config import Settings
from .tools import ToolRegistry
from .weather_client import WeatherClient


def show_trace(console: Console, events: list[dict]) -> None:
    """Present execution details in a readable terminal table."""
    if not events:
        console.print("[dim]No weather tools were called.[/dim]")
        return
    table = Table(title="Weather tool activity", title_style="bold cyan", border_style="dim")
    table.add_column("Tool", style="cyan")
    table.add_column("Location / input")
    table.add_column("Status")
    table.add_column("Time", justify="right")
    for event in events:
        location = event.get("location") or {}
        label = ", ".join(str(location[k]) for k in ("name", "admin1", "country") if location.get(k))
        label = label or event.get("arguments", {}).get("city", "—")
        status = Text("Success" if event["success"] else event["summary"],
                      style="green" if event["success"] else "red")
        table.add_row(Text(event["tool"]), Text(label), status, f'{event["duration_ms"]:.1f} ms')
    console.print(table)


def main() -> int:
    parser = argparse.ArgumentParser(description="Ask WeatherAgent about the weather.")
    parser.add_argument("--question", help="Ask one question and exit")
    parser.add_argument("--trace", action="store_true", help="Show actual tool execution details")
    args = parser.parse_args()
    console = Console()
    try:
        settings = Settings.load()
    except ValueError as exc:
        console.print(Text(str(exc), style="red"))
        return 1
    weather = WeatherClient()
    try:
        agent = WeatherAgent.create(settings, ToolRegistry(weather))

        def ask(question: str) -> bool:
            try:
                console.print(Panel(Text(agent.ask(question)), title="WeatherAgent",
                                    border_style="cyan", padding=(0, 1)))
                ok = True
            except AgentError as exc:
                console.print(Text(str(exc), style="red"))
                ok = False
            if args.trace:
                show_trace(console, agent.tools.trace)
            return ok

        if args.question is not None:
            return 0 if ask(args.question) else 1
        console.print(Panel("Ask about current weather or forecasts.\n"
                            "Try: What’s the weather in Hyderabad? / Will it rain in Tokyo tomorrow?\n"
                            "/clear resets the conversation · /exit quits", title="WeatherAgent"))
        while True:
            try:
                question = console.input("[bold]You > [/]").strip()
                if question == "/exit":
                    break
                if question == "/clear":
                    agent.clear()
                    console.print("Conversation cleared.")
                elif question:
                    ask(question)
            except (KeyboardInterrupt, EOFError):
                console.print("\nGoodbye.")
                break
    finally:
        weather.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
