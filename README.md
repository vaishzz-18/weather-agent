# WeatherAgent

**Natural Language Weather Assistant with LLM Tool Calling**

WeatherAgent connects natural-language questions to real Open-Meteo weather data using Gemini's native function calling. The CLI is the primary interface. An optional Streamlit dashboard uses the same agent and tools.

[![Python](https://img.shields.io/badge/Python-3.11%2B-blue)](https://www.python.org/)
[![Gemini](https://img.shields.io/badge/Gemini-Gen%20AI%20SDK-4285F4)](https://ai.google.dev/)
[![Open-Meteo](https://img.shields.io/badge/Weather-Open--Meteo-1679A5)](https://open-meteo.com/)
[![Streamlit](https://img.shields.io/badge/Optional-Streamlit-FF4B4B)](https://streamlit.io/)

[Quick start](#quick-start) · [CLI demo](#cli-demonstration) · [Optional dashboard](#optional-streamlit-interface) · [Live dashboard](https://weather-agent-app-assignment.streamlit.app/) · [Architecture](#system-architecture) · [Tests](#testing-and-verification) · [Structure](#project-structure)

## Assignment objective

Developed as a technical assignment for AdhokAI. The application lets an LLM decide whether a question needs weather data, request a structured function call, and use the returned data to formulate an answer. This repository is an independent assignment submission.

## Key features

- Native Gemini function calls with validated, allowlisted Python execution
- Current conditions and daily forecasts from Open-Meteo, with metric and imperial units
- City resolution and clarification for comparable ambiguous matches
- Interactive and single-question CLI, optional tool activity, and multi-turn history
- Multi-location queries, bounded tool loops, and structured service errors
- Deterministic tests and opt-in live tests
- Optional Streamlit chat dashboard

## CLI demonstration

After [Quick start](#quick-start), launch the interactive CLI.

~~~bash
python -m weather_agent.cli
python -m weather_agent.cli --question "What's the weather in Hyderabad, India?"
python -m weather_agent.cli --trace --question "Will it rain in Bengaluru tomorrow?"
~~~

Inside the CLI, use /clear to reset history and /exit to quit. Try “Compare the weather in Delhi and Mumbai” or ask about Hyderabad, then “What about tomorrow?” The --trace flag adds a readable tool activity table.

![CLI startup and a successful Hyderabad weather response](screenshots/cli-startup-weather.png)

The follow-up below uses the preceding city context.

![CLI follow-up forecast for Hyderabad](screenshots/cli-multi-turn.png)

### City comparison

![CLI comparison of Delhi and Mumbai](screenshots/cli-city-comparison.png)

### Forecast and imperial units

![CLI rain forecast and Tokyo weather in Fahrenheit](screenshots/cli-forecast-imperial.png)

### Error handling

![CLI clarification and unknown-city responses](screenshots/cli-error-handling.png)

<details>
<summary>Earlier CLI capture before the Markdown rendering fix</summary>

![Earlier CLI output showing unrendered Markdown](screenshots/cli-before-markdown-fix.png)

</details>

See the [capture guide](screenshots/README.md) for additional views.

## How native function calling works

1. The user enters a question. The agent sends it, recent history and tool declarations to Gemini.
2. Gemini chooses whether to answer directly or request a function with structured arguments.
3. Python validates the arguments and dispatches only an allowlisted weather function.
4. WeatherClient geocodes the city and fetches data from Open-Meteo.
5. The agent returns the structured result to Gemini, preserving the original model content and call ID.
6. Gemini produces an answer or requests another tool. The loop stops at its configured limits.

The model requests functions. Python executes them. This excerpt from [weather_agent/agent.py](weather_agent/agent.py) shows the response handoff inside the loop.

~~~python
turn.append(content)
parts = []
for call in calls:
    result = self.tools.execute(call.name or "", dict(call.args or {}))
    parts.append(types.Part.from_function_response(
        name=call.name or "unknown", response=result, id=call.id))
turn.append(types.Content(role="user", parts=parts))
~~~

## System architecture

~~~mermaid
flowchart LR
    CLI[CLI] --> Agent[WeatherAgent]
    UI[Optional Streamlit] --> Agent
    Agent <--> Gemini[Gemini]
    Agent --> Tools[ToolRegistry and validation]
    Tools --> Client[WeatherClient]
    Client --> Geo[Open-Meteo geocoding]
    Client --> Weather[Open-Meteo weather]
    Client --> Tools
    Tools --> Agent
~~~

~~~mermaid
sequenceDiagram
    participant U as User
    participant A as WeatherAgent
    participant G as Gemini
    participant T as ToolRegistry
    participant W as WeatherClient
    participant O as Open-Meteo
    U->>A: Question
    A->>G: History and tool declarations
    G-->>A: Native function call
    A->>T: Name and arguments
    T->>T: Validate arguments
    T->>W: Execute weather request
    W->>O: Geocode and fetch weather
    O-->>W: Weather data
    W-->>T: Structured result
    T-->>A: Tool result
    A->>G: Function response
    G-->>A: Final answer
    A-->>U: Display answer
~~~

## Available tools

| Function | Purpose | Required | Optional | Returns |
| --- | --- | --- | --- | --- |
| get_current_weather | Current conditions | city | country, units | Location, time, temperature, apparent temperature, humidity, wind, precipitation, condition and units |
| get_weather_forecast | Daily outlook | city | days, country, units | Location, local dates, low/high, conditions, precipitation probability, wind and units |

Units are metric or imperial, with metric as the default. Forecast days range from 1 to 7 and default to 3. Country accepts a name or two-letter code. Results include source and status; failures return structured errors. Fields can be unavailable.

## Technology stack

| Component | Role |
| --- | --- |
| Python and Rich | Explicit execution loop and terminal presentation |
| Google Gen AI SDK | Native Gemini declarations and responses without an orchestration framework |
| Open-Meteo | Public geocoding and weather endpoints |
| HTTPX and Pydantic | HTTP requests and validated inputs and responses |
| python-dotenv and pytest | Local configuration and automated tests |
| Streamlit | Optional browser interface |

## Quick start

Replace YOUR-USERNAME with the GitHub owner once the repository is published.

~~~bash
git clone https://github.com/YOUR-USERNAME/weather-agent.git
cd weather-agent
python -m venv .venv
~~~

Activate the environment in PowerShell with `.\.venv\Scripts\Activate.ps1`, or on macOS/Linux with `source .venv/bin/activate`. If PowerShell activation is restricted, invoke `.\.venv\Scripts\python.exe` directly in place of python.

~~~bash
python -m pip install -r requirements-core.txt
~~~

Copy .env.example to .env using `Copy-Item .env.example .env` in PowerShell or `cp .env.example .env` on macOS/Linux. Set GEMINI_API_KEY locally using a key from [Google AI Studio](https://aistudio.google.com/). Set GEMINI_MODEL to a function-calling model available to your API project. The default is gemini-3.8-flash. Model access and quotas vary. Open-Meteo requires no key for the public endpoints used here.

~~~bash
python -m weather_agent.cli
~~~

## Optional Streamlit Interface

The dashboard is an additional demonstration using the same agent, tools and weather client. It provides chat, current-condition cards, forecast tables, example questions, session reset and expandable tool activity.

[Open the deployed WeatherAgent dashboard](https://weather-agent-app-assignment.streamlit.app/)

The dashboard may require Streamlit sign-in. An unauthenticated check redirected to Streamlit authentication.

![Streamlit dashboard showing a Dharwad weather response and tool activity](screenshots/streamlit-dashboard.png)

~~~bash
python -m pip install -r requirements-ui.txt
python -m streamlit run app.py
~~~

For Community Cloud setup, see the [deployment instructions](docs/deployment.md).

## Project structure

~~~text
weather_agent/
  agent.py           Native calling loop and conversation history
  cli.py             Interactive and single-question interface
  config.py          Environment and secret configuration
  schemas.py         Validated inputs and API records
  terminal.py        Terminal cards and activity tables
  tools.py           Declarations, dispatch and execution trace
  weather_client.py  Geocoding and weather API requests
tests/               Deterministic and opt-in live tests
docs/                Architecture, interview notes and deployment guide
screenshots/         Capture guide
app.py               Optional Streamlit entry point
requirements*.txt   Core, test and dashboard dependencies
~~~

## Error handling and reliability

Missing locations prompt clarification through the model. Unknown or ambiguous cities produce structured tool errors. HTTP timeouts and server errors receive a bounded retry; rate limits and invalid responses are reported. Tool arguments are validated before execution. Gemini failures and missing credentials produce user-facing errors. The loop allows five tool rounds and ten calls per question.

The system instructions ask Gemini to use retrieved data and acknowledge failures. Model compliance can vary, so factual accuracy is not guaranteed.

## Testing and verification

~~~bash
python -m pip install -r requirements-dev.txt
python -m pytest -q
~~~

The default suite uses mocked HTTP and Gemini responses. It covers validation, orchestration, history, errors and terminal output. Live tests require explicit opt-in and network access.

In PowerShell, set `$env:RUN_LIVE_WEATHER="1"` or `$env:RUN_LIVE_GEMINI="1"`, then run `python -m pytest -q -m live tests/test_live.py`. Remove the environment variables afterward. On macOS/Linux, prefix the command with the desired variable assignment.

Final audit results

| Check | Result |
| --- | --- |
| Deterministic suite | 31 passed, 2 live tests skipped |
| Live Open-Meteo | Passed |
| Configured Gemini model, gemini-3.8-flash | Failed with HTTP 504 deadline exceeded during audit |
| Alternate Gemini model, gemini-3.1-flash-lite | Live end-to-end test passed |

Mocked orchestration tests do not establish live model availability. Retry the configured model or select an available model in GEMINI_MODEL.

## Design decisions and trade-offs

The CLI keeps the assignment focused on native calling. Python owns execution and validation, while WeatherClient isolates API details. The optional dashboard reuses this logic. A database, RAG system and multi-agent framework are unnecessary for session-based weather queries.

## Security and configuration

Credentials are loaded from environment variables, local .env or Streamlit secrets. Secret files are ignored by Git. Tool dispatch is allowlisted, inputs are validated, and tool execution is bounded. The dashboard also limits question length and requests per session. These limits cannot prevent public quota abuse. Use restricted keys and provider-side quotas for hosted demos.

## Known limitations

External service availability and Gemini quotas can interrupt requests. Forecasts are estimates. Geocoding uses a population heuristic and may need clarification. Conversation history is limited to eight completed turns and is not persisted. Public deployment needs separate access and quota review.

## Attribution and author

Weather and geocoding data come from [Open-Meteo](https://open-meteo.com/), with location data from [GeoNames](https://www.geonames.org/). Gemini is provided by Google. Review provider terms for your use case.

**Vaishnavi V Pagad** · Technical assignment submission for AdhokAI

[Interview notes](docs/interview_notes.md) · [Architecture notes](docs/architecture.md) · [GitHub publication](docs/publication.md) · [Submission email draft](docs/submission_email.md)
