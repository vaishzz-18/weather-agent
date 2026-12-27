# Interview notes

## 60-second explanation

WeatherAgent is a Python CLI that connects Gemini to Open-Meteo. The model reads the user's question and decides whether to request a native function call. My agent validates the arguments, runs an allowlisted weather function and sends the actual result back to Gemini. Gemini then summarizes the result. The CLI supports follow-up questions, optional tool traces and clear error messages. I tested the components with mocked APIs and verified Open-Meteo live. The Gemini round trip still needs a valid key for live verification.

## How the code works

- `agent.py` sends system instructions, conversation history and function declarations to Gemini. It preserves the model's original content and adds function responses with matching IDs.
- `tools.py` validates arguments and dispatches only the two supported tools. It records actual execution timing and outcomes.
- `weather_client.py` resolves a location, fetches weather and maps WMO codes. Ambiguous matches produce a clarification result.
- `schemas.py` validates tool inputs and API records. Optional missing measurements remain null.
- `cli.py` handles input, output, reset and exit. `config.py` loads the local key and configurable model.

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
