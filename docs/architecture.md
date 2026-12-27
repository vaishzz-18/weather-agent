# Architecture

The CLI constructs a `WeatherAgent` with a `ToolRegistry` and `WeatherClient`. The registry exposes two native Gemini function declarations and validates arguments through Pydantic. Only the two explicitly named methods can run.

The client resolves city names through Open-Meteo geocoding, then queries the forecast endpoint with the resolved coordinates and local timezone. It retains API units and converts WMO codes into descriptions. Expected failures become structured tool errors.

The agent retains complete turns, including original model content and function responses. This preserves model metadata such as thought signatures. Each question is limited to five tool rounds and ten tool calls. The latest eight completed turns are retained. Failed turns are not saved.

The CLI displays the final answer and optionally the execution trace. Tests use HTTPX mock transports and SDK content objects. Live tests require explicit environment flags.
