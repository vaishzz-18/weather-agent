# WeatherAgent

WeatherAgent is a command-line weather assistant built for the AdhokAI technical assignment. It uses Gemini's native function calling to turn natural-language questions into validated Python tool calls, retrieves real weather data from Open-Meteo, and returns the results to Gemini for a concise answer.

## Features

- Current conditions and daily forecasts, with metric or imperial units
- City geocoding, country filtering and clarification for ambiguous matches
- Multi-turn conversations, comparisons and bounded tool execution
- Optional execution traces with validated arguments, duration and result status
- Structured errors for network, input and API failures
- Deterministic tests and opt-in live integration tests

## Stack

Python 3.11+, Google Gen AI SDK, Open-Meteo, HTTPX, Pydantic, python-dotenv, Rich and pytest.

## Architecture

```mermaid
flowchart LR
    U[CLI user] --> A[WeatherAgent]
    A <--> G[Gemini]
    A --> T[Validated tool registry]
    T --> W[WeatherClient]
    W --> C[Open-Meteo geocoding]
    W --> F[Open-Meteo forecast API]
    W --> T
    T --> A
```

```mermaid
sequenceDiagram
    User->>Agent: Weather question
    Agent->>Gemini: History and tool declarations
    Gemini-->>Agent: Native function call
    Agent->>Weather tool: Validated arguments
    Weather tool->>Open-Meteo: Geocode and fetch weather
    Open-Meteo-->>Weather tool: Actual data
    Weather tool-->>Agent: Structured result
    Agent->>Gemini: Function response
    Gemini-->>Agent: Grounded answer
    Agent-->>User: Answer
```

The agent sends explicit function declarations with the question and history. Gemini can return text or native function calls. The agent validates each call, executes only allowlisted tools, preserves the original model content and sends matching function responses back. It repeats until Gemini answers or a limit is reached. Complete turns are retained for follow-up questions.

## Installation

From the repository directory, using PowerShell

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
Copy-Item .env.example .env
```

Edit the local `.env` file and set `GEMINI_API_KEY` to your Google AI Studio API key. Set `GEMINI_MODEL` to a function-calling model available to your account. The default is `gemini-3.8-flash`, listed in the [Google model documentation](https://ai.google.dev/gemini-api/docs/models/gemini-3.8-flash). Availability and quotas depend on your account. Open-Meteo's public endpoint needs no key for this demonstration.

## Run

```powershell
.\.venv\Scripts\python.exe -m weather_agent.cli
.\.venv\Scripts\python.exe -m weather_agent.cli --question "What's the weather in Hyderabad, India?"
.\.venv\Scripts\python.exe -m weather_agent.cli --trace --question "Will it rain in Bengaluru tomorrow?"
```

In interactive mode, use `/clear` to reset history and `/exit` to quit. Try comparing Delhi and Mumbai, asking for Tokyo in Fahrenheit, or following a current-weather question with “What about tomorrow?”

The CLI displays weather cards with local time, units and source. The `--trace` option adds a compact tool activity table. Forecasts appear in a daily table.

## Browser interface

Install the optional UI dependencies and start Streamlit from the repository directory.

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-ui.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

The browser interface uses the same agent and weather client as the CLI. It displays current conditions as metric cards, forecasts in a table, and tool activity in an expandable section. Conversation history is scoped to the browser session.

## Tests

```powershell
.\.venv\Scripts\python.exe -m pytest -q
$env:RUN_LIVE_WEATHER="1"
.\.venv\Scripts\python.exe -m pytest -q -m live tests/test_live.py
Remove-Item Env:RUN_LIVE_WEATHER
# After configuring a Gemini key
$env:RUN_LIVE_GEMINI="1"
.\.venv\Scripts\python.exe -m pytest -q -m live tests/test_live.py
Remove-Item Env:RUN_LIVE_GEMINI
```

Verification during implementation

| Check | Result |
| --- | --- |
| Deterministic suite | 29 passed, 2 live tests skipped |
| Open-Meteo live test | 1 passed, Gemini test skipped |
| Gemini native round trip | Passed live end-to-end test with locally configured credentials |
| Live CLI and follow-up | Passed using `gemini-3.1-flash-lite`; configured `gemini-3.8-flash` later returned HTTP 503 |
| CLI help and missing-key startup | Verified |

Mocked agent tests exercise native SDK content objects, tool responses, multiple calls, history and failures. The opt-in Gemini test separately verified a real native tool call and final answer.

If Gemini reports high demand, retry later or set `GEMINI_MODEL` to another function-calling model available to your account. The CLI limits request time and retries.

## Repository

```text
weather_agent/
  agent.py           Gemini loop and session history
  cli.py             Interactive and single-question CLI
  terminal.py        Weather cards and tool activity formatting
  config.py          Environment configuration
  schemas.py         Validated inputs and API records
  tools.py           Tool declarations, allowlist and trace
  weather_client.py  Geocoding, weather requests and WMO codes
tests/              Unit and opt-in live tests
docs/               Architecture and interview notes
requirements*.txt  Runtime and test dependencies
app.py             Streamlit browser interface
```

## Reliability and security

HTTP requests use timeouts and a single retry for timeouts or server errors. Invalid responses and rate limits become structured errors. Location resolution uses exact normalized names when possible and asks for clarification when comparable matches remain. A dominant population can select a well-known city, so include a country for precision. Forecasts cover one to seven local days and are estimates, not guarantees.

Keys stay in the environment or ignored `.env` file. Tool dispatch is allowlisted and arguments are validated. Traces contain tool metadata and locations, so review them before sharing. Model instructions require grounded weather answers, though model compliance can vary. No database or authentication is used.

Weather data and geocoding are provided by [Open-Meteo](https://open-meteo.com/), with location data based on [GeoNames](https://www.geonames.org/). Check Open-Meteo's terms for commercial use.

## GitHub upload

After configuring the key locally and completing the live Gemini test, create an empty GitHub repository. Review the files and run the following commands, replacing the remote URL with your repository URL. If the implementation is already committed, skip the commit command.

```powershell
git status
git add .
git diff --cached --stat
git commit -m "Implement native Gemini weather assistant"
git branch -M main
git remote add origin https://github.com/YOUR-USERNAME/WeatherAgent.git
git push -u origin main
```

Suggested submission description

> WeatherAgent is a Python CLI that uses Gemini native function calling to retrieve current weather and forecasts from Open-Meteo. It includes validated tool inputs, conversation history, execution traces and automated tests.

## Author

Vaishnavi V Pagad
