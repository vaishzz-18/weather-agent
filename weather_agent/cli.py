"""Interactive and single-question command line interface."""
import argparse
from rich import box
from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel
from rich.text import Text

from .agent import AgentError, WeatherAgent
from .config import Settings
from .terminal import show_trace, show_weather
from .tools import ToolRegistry
from .weather_client import WeatherClient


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
                with console.status("[cyan]Checking weather…[/cyan]", spinner="dots"):
                    answer = agent.ask(question)
                for result in agent.tools.results:
                    show_weather(console, result)
                console.print(Panel(Markdown(answer), title="Assistant", title_align="left",
                                    border_style="dim", box=box.ROUNDED, padding=(0, 2)))
                ok = True
            except AgentError as exc:
                console.print(Panel(Text(str(exc), style="red"), title="Request failed",
                                    title_align="left", border_style="red", box=box.ROUNDED))
                ok = False
            if args.trace:
                show_trace(console, agent.tools.trace)
            return ok

        if args.question is not None:
            return 0 if ask(args.question) else 1
        console.print(Panel(
            Text.from_markup("[bold cyan]WeatherAgent[/bold cyan]\n"
                             "Live weather and forecasts from Open-Meteo\n\n"
                             "[dim]Try: What’s the weather in Dharwad?\n"
                             "/clear  Reset conversation     /exit  Quit[/dim]"),
            border_style="cyan", box=box.ROUNDED, padding=(1, 2)))
        while True:
            try:
                question = console.input("[bold cyan]You[/bold cyan] [dim]›[/dim] ").strip()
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
