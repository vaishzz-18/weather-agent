"""Interactive and single-question command line interface."""
import argparse
import json

from rich.console import Console
from rich.panel import Panel
from rich.text import Text

from .agent import AgentError, WeatherAgent
from .config import Settings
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
                console.print(Text(agent.ask(question), style="cyan"))
                ok = True
            except AgentError as exc:
                console.print(Text(str(exc), style="red"))
                ok = False
            if args.trace:
                console.print(Text(json.dumps(agent.tools.trace, indent=2, ensure_ascii=False)))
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
