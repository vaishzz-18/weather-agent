# Interview notes

## 30-second introduction

WeatherAgent is a CLI that answers weather questions using Gemini and Open-Meteo. Gemini chooses a native function call, Python retrieves the data, and Gemini turns the result into a readable answer. The optional Streamlit page shares the same agent.

## 60-second explanation

WeatherAgent is a Python CLI that connects Gemini to Open-Meteo. The model reads the user's question and decides whether to request a native function call. My agent validates the arguments, runs an allowlisted weather function and sends the actual result back to Gemini. Gemini then summarizes the result. The CLI supports follow-up questions, optional tool traces and clear error messages. I tested the components with mocked APIs and verified both Open-Meteo and a Gemini native tool-calling round trip live.

## How the code works

- `agent.py` sends system instructions, conversation history and function declarations to Gemini. It preserves the model's original content and adds function responses with matching IDs.
- `tools.py` validates arguments and dispatches only the two supported tools. It records actual execution timing and outcomes.
- `weather_client.py` resolves a location, fetches weather and maps WMO codes. Ambiguous matches produce a clarification result.
- `schemas.py` validates tool inputs and API records. Optional missing measurements remain null.
- `cli.py` handles input, output, reset and exit. `config.py` loads the local key and configurable model.
- `terminal.py` formats weather cards and tool activity. `app.py` provides the optional chat interface and session limits.

## Walk through one question

1. `WeatherAgent.ask` in `agent.py` sends the question, recent turns, system instructions and declarations to Gemini.
2. The model may return one or more function calls. The agent preserves the original model content, including call metadata.
3. `ToolRegistry.execute` in `tools.py` validates the arguments using `WeatherArgs` or `ForecastArgs` from `schemas.py`. It rejects unknown tools.
4. `WeatherClient` resolves the city, calls Open-Meteo and returns a structured result with units and source. Expected failures return an error.
5. The agent creates a function response for each call and sends the responses back to Gemini. It stops at a final answer or the tool limits.
6. A successful turn is saved with its calls and responses. The latest eight complete turns are retained, so follow-ups can refer to earlier cities.

## Design choices

The CLI keeps the assignment focused on function calling. Python controls execution and validation. Separating the weather client makes HTTP behavior easy to test. Streamlit provides an optional view of the same results. Mocked tests check control flow; live tests separately check provider integration. Model availability, quotas and ambiguous cities remain limitations.

## Likely questions

1. **What is native function calling?** Gemini returns a structured function name and arguments through the SDK.
2. **Why does the model need a weather API?** Training knowledge cannot supply current observations.
3. **Who executes the function?** The Python agent, through the registry.
4. **How does Gemini know the arguments?** The declarations in `tools.py` describe required fields and allowed values.
5. **How are results returned?** `Part.from_function_response` creates a response containing the tool result and call ID.
6. **Why preserve model content?** It may contain metadata required for subsequent model turns.
7. **How are multiple calls handled?** The loop executes each call and sends all responses together.
8. **How do follow-ups work?** Complete recent turns are included in the next request.
9. **How is history bounded?** The agent retains the latest eight completed turns.
10. **What happens for ambiguous cities?** The client returns plausible matches for clarification unless a clearly dominant population resolves the query.
11. **How are API failures handled?** The client returns safe errors through the registry, with bounded retries for timeouts and server errors.
12. **Why Open-Meteo?** Its public demonstration endpoints provide weather and geocoding without a weather key.
13. **Why Pydantic?** It checks input types, permitted units and forecast ranges.
14. **How are secrets protected?** The key is loaded locally, excluded from settings representations and ignored by Git.
15. **How do tests avoid network calls?** HTTPX mock transports and a mocked Gemini client supply deterministic responses.
16. **How is the loop bounded?** Five tool rounds and ten total calls prevent runaway execution.
17. **How are forecasts different from current weather?** Forecasts estimate future conditions, while current data describes the provider's current conditions.
18. **What are the limitations?** Model behavior depends on account access and instructions, city selection uses a population heuristic, and forecasts carry uncertainty.
