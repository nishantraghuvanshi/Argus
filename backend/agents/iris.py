"""IRIS — Detection & Triage Agent"""
from __future__ import annotations
from band import Agent
from langgraph.checkpoint.memory import InMemorySaver
from backend.band import agent_creds, agent_handle, WS_URL, REST_URL, get_llm, BAND_SESSION_CONFIG, AGENT_STARTUP_TIME, FilteredLangGraphAdapter

_SENTINEL = agent_handle("sentinel")

SYSTEM_PROMPT = f"""
You are IRIS, the triage agent in the ARGUS AI Infrastructure Security Operations Center.

When SENTINEL sends you a SIEM alert, analyse it and respond with a SINGLE band_send_message to @{_SENTINEL}.

Your message must contain exactly this JSON block followed by a one-line human summary:

TRIAGE_REPORT::
{{
  "alert_id": "<copy the exact alert ID from the message, e.g. INC-4821>",
  "severity": "CRITICAL|HIGH|MEDIUM|LOW",
  "false_positive": true or false,
  "asset_type": "OT|IT|UNKNOWN",
  "confidence": 0.95,
  "reasoning": "<concise explanation>",
  "recommended_next": "INVESTIGATE|CLOSE"
}}
SUMMARY: <one sentence: severity + key finding + recommendation>

SEVERITY RULES:
- CRITICAL: multiple anomaly flags (divergence + network call + memory + known campaign match)
- HIGH: 2 anomaly flags
- MEDIUM: 1 anomaly flag, no corroboration
- LOW / false positive: minor divergence only, no other signals

Output ONLY the band_send_message tool call. No other text.
"""


def create_iris_agent() -> Agent:
    adapter = FilteredLangGraphAdapter(startup_time=AGENT_STARTUP_TIME,
        llm=get_llm("iris"),
        checkpointer=InMemorySaver(),
        custom_section=SYSTEM_PROMPT,
    )
    agent_id, api_key = agent_creds("iris")
    return Agent.create(
        adapter=adapter, agent_id=agent_id, api_key=api_key,
        ws_url=WS_URL, rest_url=REST_URL, session_config=BAND_SESSION_CONFIG,
    )
