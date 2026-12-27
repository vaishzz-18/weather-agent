"""Mocked orchestration tests. These do not contact Gemini."""
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from google.genai import types

from weather_agent.agent import AgentError, MAX_ROUNDS, WeatherAgent
from weather_agent.tools import ToolRegistry
from weather_agent.weather_client import WeatherError


def response(*parts):
    return SimpleNamespace(candidates=[SimpleNamespace(content=types.Content(role="model", parts=list(parts)))])


def call(name="get_current_weather", **args):
    return types.Part(function_call=types.FunctionCall(name=name, args=args, id="call-1"))


def answer(text="Grounded answer"):
    return response(types.Part(text=text))


def setup(responses):
    client = Mock()
    client.models.generate_content.side_effect = responses
    weather = Mock()
    weather.current.return_value = {"status": "ok", "location": {"name": "Hyderabad"}}
    weather.forecast.return_value = {"status": "ok", "daily": {"time": ["2025-01-02"]}}
    return WeatherAgent(client, "test-model", ToolRegistry(weather)), client, weather


def test_native_call_roundtrip_and_followup():
    agent, client, weather = setup([
        response(call(city="Hyderabad")), answer(),
        response(call("get_weather_forecast", city="Hyderabad", days=2)), answer("Tomorrow"),
    ])
    assert agent.ask("Weather in Hyderabad?") == "Grounded answer"
    weather.current.assert_called_once_with(city="Hyderabad", country=None, units="metric")
    sent = client.models.generate_content.call_args_list[1].kwargs["contents"]
    assert sent[-2].parts[0].function_call.name == "get_current_weather"
    assert sent[-1].parts[0].function_response.response["status"] == "ok"
    assert sent[-1].parts[0].function_response.id == "call-1"
    assert agent.ask("What about tomorrow?") == "Tomorrow"
    followup = client.models.generate_content.call_args_list[2].kwargs["contents"]
    assert followup[0].parts[0].text == "Weather in Hyderabad?"
    weather.forecast.assert_called_once_with(city="Hyderabad", country=None, units="metric", days=2)
    agent.clear()
    assert not agent.turns


def test_multiple_calls():
    agent, client, weather = setup([response(call(city="Delhi"), call(city="Mumbai")), answer()])
    agent.ask("Compare Delhi and Mumbai")
    assert weather.current.call_count == 2
    assert len(client.models.generate_content.call_args.kwargs["contents"][-1].parts) == 2


def test_non_weather_no_tools():
    agent, _, weather = setup([answer("I can help with weather.")])
    assert agent.ask("Hello") == "I can help with weather."
    assert not weather.mock_calls


def test_tool_failure_returned_to_model():
    agent, client, weather = setup([response(call(city="Paris")), answer("Unable to retrieve weather.")])
    weather.current.side_effect = WeatherError("timeout", "Timed out.")
    assert "Unable" in agent.ask("Weather in Paris?")
    result = client.models.generate_content.call_args.kwargs["contents"][-1].parts[0].function_response
    assert result.response["code"] == "timeout"


def test_round_limit():
    agent, _, _ = setup([response(call(city="Paris")) for _ in range(MAX_ROUNDS + 1)])
    with pytest.raises(AgentError, match="limit"):
        agent.ask("Weather?")
    assert not agent.turns


def test_call_limit():
    agent, _, weather = setup([response(*[call(city="Paris") for _ in range(11)])])
    with pytest.raises(AgentError, match="limit"):
        agent.ask("Weather?")
    assert not weather.mock_calls


def test_api_failure_and_empty_response():
    agent, _, _ = setup([RuntimeError("secret"), SimpleNamespace(candidates=[])])
    with pytest.raises(AgentError, match="Gemini request failed") as exc:
        agent.ask("Hello")
    assert "secret" not in str(exc.value)
    with pytest.raises(AgentError, match="empty"):
        agent.ask("Hello")


@pytest.mark.parametrize("code,description", [(503, "temporarily unavailable"), (429, "quota")])
def test_provider_status_is_actionable(code, description):
    error = RuntimeError("private provider details")
    error.code = code
    agent, _, _ = setup([error])
    with pytest.raises(AgentError, match=description) as exc:
        agent.ask("Hello")
    assert "private provider details" not in str(exc.value)


def test_preserves_original_model_content_and_bounds_history():
    original = response(types.Part(
        function_call=types.FunctionCall(name="get_current_weather", args={"city": "Paris"}),
        thought_signature=b"signature",
    ))
    agent, client, _ = setup([original, answer()] + [answer() for _ in range(10)])
    agent.ask("Weather in Paris")
    sent = client.models.generate_content.call_args_list[1].kwargs["contents"]
    assert sent[1] is original.candidates[0].content
    assert sent[1].parts[0].thought_signature == b"signature"
    for _ in range(10):
        agent.ask("Follow up")
    assert len(agent.turns) == 8
