from unittest.mock import Mock

from weather_agent import cli


def test_single_question_cli(monkeypatch, capsys):
    monkeypatch.setattr("sys.argv", ["cli", "--question", "Hello", "--trace"])
    monkeypatch.setattr(cli.Settings, "load", lambda: object())
    weather = Mock()
    monkeypatch.setattr(cli, "WeatherClient", lambda: weather)
    agent = Mock()
    agent.ask.return_value = "Hello from the assistant"
    agent.tools.trace = []
    agent.tools.results = []
    monkeypatch.setattr(cli.WeatherAgent, "create", lambda *_: agent)
    assert cli.main() == 0
    agent.ask.assert_called_once_with("Hello")
    weather.close.assert_called_once()
    assert "Hello from the assistant" in capsys.readouterr().out


def test_missing_key_startup(monkeypatch, capsys):
    monkeypatch.setattr("sys.argv", ["cli"])
    def missing():
        raise ValueError("Set GEMINI_API_KEY locally.")
    monkeypatch.setattr(cli.Settings, "load", missing)
    assert cli.main() == 1
    assert "GEMINI_API_KEY" in capsys.readouterr().out


def test_assistant_markdown_is_rendered(monkeypatch, capsys):
    monkeypatch.setattr("sys.argv", ["cli", "--question", "Hello"])
    monkeypatch.setattr(cli.Settings, "load", lambda: object())
    monkeypatch.setattr(cli, "WeatherClient", Mock)
    agent = Mock()
    agent.ask.return_value = "* **Current weather observations:** Live conditions.\n* **Forecasts:** Daily outlook."
    agent.tools.results = []
    monkeypatch.setattr(cli.WeatherAgent, "create", lambda *_: agent)
    assert cli.main() == 0
    output = capsys.readouterr().out
    assert "Current weather observations:" in output
    assert "Forecasts:" in output
    assert "**" not in output
