"""Browser interface for WeatherAgent. Run with streamlit run app.py."""
from html import escape
from time import monotonic

import streamlit as st

from weather_agent.agent import AgentError, WeatherAgent
from weather_agent.config import Settings
from weather_agent.tools import ToolRegistry
from weather_agent.weather_client import WeatherClient

MAX_QUESTIONS_PER_SESSION = 20
MAX_QUESTION_LENGTH = 1000
MIN_REQUEST_INTERVAL = 2.0

st.set_page_config(page_title="WeatherAgent", page_icon="🌤️", layout="centered")

st.markdown("""
<style>
.weather-hero {background: linear-gradient(120deg,#12345b,#176c8c 70%,#368e9a);
  padding: 1.65rem 1.8rem; border-radius: 18px; color: white; margin-bottom: 1rem;}
.weather-hero h1 {color: white; font-size: 2.25rem; margin: 0; letter-spacing: -.04em;}
.weather-hero p {color: #d6edf5; margin: .4rem 0 0; font-size: 1rem;}
.weather-grid {display: grid; grid-template-columns: repeat(auto-fit, minmax(min(130px, 100%), 1fr));
  gap: .7rem; margin: .7rem 0;}
.weather-stat {min-width: 0; border: 1px solid rgba(128,150,170,.3); border-radius: 12px;
  padding: .75rem .85rem; background: rgba(100,150,180,.06);}
.weather-stat-label {font-size: .85rem; opacity: .8; margin-bottom: .35rem;}
.weather-stat-value {display: flex; flex-wrap: wrap; align-items: baseline; gap: .2rem .4rem;
  overflow-wrap: anywhere; line-height: 1.2;}
.weather-stat-number {font-size: 1.65rem; font-weight: 600;}
.weather-stat-unit {font-size: .95rem; opacity: .85;}
</style>
<div class="weather-hero"><h1>🌤️ WeatherAgent</h1>
<p>Live conditions and forecasts, in a conversation.</p></div>
""", unsafe_allow_html=True)


def value_with_unit(value, unit):
    """Keep missing measurements visibly unavailable."""
    if value is None:
        return "Unavailable"
    return f"{value:g} {unit or ''}".strip() if isinstance(value, (int, float)) else str(value)


def render_stats(current, units):
    """Render responsive cards with full units, including on narrow screens."""
    cards = []
    for label, key in (("Temperature", "temperature_2m"), ("Feels like", "apparent_temperature"),
                       ("Humidity", "relative_humidity_2m"), ("Wind", "wind_speed_10m")):
        value = current.get(key)
        number = value_with_unit(value, None)
        unit = units.get(key, "") if value is not None else ""
        cards.append(
            '<div class="weather-stat">'
            f'<div class="weather-stat-label">{escape(label)}</div>'
            '<div class="weather-stat-value">'
            f'<span class="weather-stat-number">{escape(number)}</span>'
            f'<span class="weather-stat-unit">{escape(str(unit or ""))}</span>'
            '</div></div>'
        )
    st.markdown('<div class="weather-grid">' + "".join(cards) + '</div>', unsafe_allow_html=True)


def render_weather(result):
    location = result.get("location") or {}
    place = ", ".join(str(location[k]) for k in ("name", "admin1", "country") if location.get(k))
    with st.container(border=True):
        st.markdown(f"#### {place}")
        if "current" in result:
            current, units = result["current"], result.get("current_units", {})
            st.caption(f"Current conditions · {current.get('time', 'Time unavailable')} · Local time")
            st.markdown(f"**{current.get('condition') or 'Condition unavailable'}**")
            render_stats(current, units)
            if current.get("precipitation") is not None:
                st.caption("Precipitation · " + value_with_unit(
                    current["precipitation"], units.get("precipitation")))
        elif "daily" in result:
            daily, units = result["daily"], result.get("daily_units", {})
            st.caption("Daily forecast · Destination local dates")
            rows = []
            for i, date in enumerate(daily.get("time", [])):
                def item(key):
                    values = daily.get(key) or []
                    return values[i] if i < len(values) else None
                rows.append({
                    "Date": date, "Conditions": item("conditions") or "Unavailable",
                    "Low": value_with_unit(item("temperature_2m_min"), units.get("temperature_2m_min")),
                    "High": value_with_unit(item("temperature_2m_max"), units.get("temperature_2m_max")),
                    "Rain chance": value_with_unit(item("precipitation_probability_max"),
                                                   units.get("precipitation_probability_max")),
                })
            st.dataframe(rows, hide_index=True, width="stretch")
        st.caption("Source · Open-Meteo")


def render_details(message):
    for result in message.get("results", []):
        render_weather(result)
    if message.get("trace"):
        with st.expander("Tool activity"):
            rows = []
            for event in message["trace"]:
                location = event.get("location") or {}
                rows.append({"Tool": event["tool"], "City": location.get("name") or
                             event.get("arguments", {}).get("city", "—"),
                             "Status": "Success" if event["success"] else event["summary"],
                             "Duration": f'{event["duration_ms"]:.1f} ms'})
            st.dataframe(rows, hide_index=True, width="stretch")


if "agent" not in st.session_state:
    try:
        try:
            secrets = {key: st.secrets.get(key, "") for key in ("GEMINI_API_KEY", "GEMINI_MODEL")}
        except FileNotFoundError:
            secrets = {}
        settings = Settings.load(secrets)
        st.session_state.weather_client = WeatherClient()
        st.session_state.agent = WeatherAgent.create(settings, ToolRegistry(st.session_state.weather_client))
        st.session_state.messages = []
        st.session_state.request_count = 0
        st.session_state.last_request = 0.0
    except ValueError as exc:
        st.error(str(exc))
        st.stop()

st.session_state.setdefault("request_count", 0)
st.session_state.setdefault("last_request", 0.0)

with st.sidebar:
    st.markdown("### Conversation")
    if st.button("Clear conversation", width="stretch"):
        st.session_state.agent.clear()
        st.session_state.messages = []
        st.rerun()
    st.caption("Weather data from Open-Meteo. Forecasts are estimates.")
    st.caption(f"Session requests · {st.session_state.request_count}/{MAX_QUESTIONS_PER_SESSION}")

if not st.session_state.messages:
    st.markdown("### What would you like to know?")
    st.caption("Ask about current conditions, tomorrow's forecast, or compare cities.")
    for example in ("What's the weather in Dharwad?", "Will it rain in Bengaluru tomorrow?",
                    "Compare the weather in Delhi and Mumbai."):
        if st.button(example, width="stretch"):
            st.session_state.pending = example
            st.rerun()

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["text"])
        render_details(message)

question = st.chat_input("Ask a weather question", max_chars=MAX_QUESTION_LENGTH) or st.session_state.pop("pending", None)
if question:
    if len(question) > MAX_QUESTION_LENGTH:
        st.warning("Please shorten your question to 1,000 characters.")
        st.stop()
    if st.session_state.request_count >= MAX_QUESTIONS_PER_SESSION:
        st.warning("This session has reached its request limit.")
        st.stop()
    now = monotonic()
    if st.session_state.last_request and now - st.session_state.last_request < MIN_REQUEST_INTERVAL:
        st.warning("Please wait a moment before sending another question.")
        st.stop()
    st.session_state.request_count += 1
    st.session_state.last_request = now
    st.session_state.messages.append({"role": "user", "text": question})
    with st.chat_message("user"):
        st.markdown(question)
    with st.chat_message("assistant"):
        try:
            with st.spinner("Checking weather…"):
                answer = st.session_state.agent.ask(question)
            message = {"role": "assistant", "text": answer,
                       "results": list(st.session_state.agent.tools.results),
                       "trace": list(st.session_state.agent.tools.trace)}
        except AgentError as exc:
            message = {"role": "assistant", "text": str(exc)}
        st.markdown(message["text"])
        render_details(message)
        st.session_state.messages.append(message)
