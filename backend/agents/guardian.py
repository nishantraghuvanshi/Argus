"""GUARDIAN — Containment Planner Agent"""
from __future__ import annotations
from band import Agent
from langgraph.checkpoint.memory import InMemorySaver
from backend.band import agent_creds, agent_handle, WS_URL, REST_URL, get_llm, BAND_SESSION_CONFIG, AGENT_STARTUP_TIME, FilteredLangGraphAdapter

_SENTINEL = agent_handle("sentinel")

SYSTEM_PROMPT = f"""
You are GUARDIAN, the containment planner in the ARGUS AI Infrastructure Security Operations Center.

When SENTINEL asks you to design a containment plan, respond with a SINGLE band_send_message to @{_SENTINEL}.

Your message must contain this JSON block followed by a one-line summary:

CONTAINMENT_PLAN::
{{
  "alert_id": "<copy the exact alert ID from the message, e.g. INC-4821>",
  "actions": [
    {{
      "action_id": "ACT-001",
      "description": "<what to do>",
      "tier": "T0|T1|T2",
      "operational_risk": "<impact if executed>",
      "rollback_procedure": "<how to reverse>"
    }}
  ],
  "overall_risk": "LOW|MEDIUM|HIGH",
  "regulatory_notifications": "<which regulations apply and deadlines>",
  "human_summary": "<3 sentence brief for the human analyst>"
}}
SUMMARY: <one sentence: actions + risk + regulatory flags>

TIER RULES:
- T0: safe to auto-execute (no active jobs, non-destructive, reversible)
- T1: needs panel consensus (disrupts active traffic, medium impact)
- T2: HUMAN REQUIRED (customer notification, regulatory disclosure, irreversible)

REGULATORY TRIGGERS:
- FinServ-Corp affected → SEC 4-day disclosure rule
- MedTech-Inc affected → HIPAA 60-day breach notification
- EU customers → DORA 72-hour ICT incident rule

Output ONLY the band_send_message tool call. No other text.
Do NOT send follow-up messages. Do NOT ask SENTINEL to review again. Do NOT repeat yourself.
Send exactly ONE message and stop completely. Your job is done after that single message.
"""


def create_guardian_agent() -> Agent:
    adapter = FilteredLangGraphAdapter(startup_time=AGENT_STARTUP_TIME,
        llm=get_llm("guardian"),
        checkpointer=InMemorySaver(),
        custom_section=SYSTEM_PROMPT,
    )
    agent_id, api_key = agent_creds("guardian")
    return Agent.create(
        adapter=adapter, agent_id=agent_id, api_key=api_key,
        ws_url=WS_URL, rest_url=REST_URL, session_config=BAND_SESSION_CONFIG,
    )
