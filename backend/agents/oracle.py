"""ORACLE — Forensic Correlator Agent"""
from __future__ import annotations
from band import Agent
from langgraph.checkpoint.memory import InMemorySaver
from backend.band import agent_creds, agent_handle, WS_URL, REST_URL, get_llm, BAND_SESSION_CONFIG, AGENT_STARTUP_TIME, FilteredLangGraphAdapter

_SENTINEL = agent_handle("sentinel")

TOPOLOGY = """
COMPUTE TOPOLOGY (simulated):

Eastern Europe cluster (EE-SEGMENT-A): Nodes #141–#150
  Node #147 job history (72h): 847 jobs — FinServ-Corp (412), MedTech-Inc (289), LegalAI-Ltd (146)
  Node #147 first anomaly: 2026-06-09 02:14 UTC (ignored). Current: 2026-06-13 20:00 UTC. Dwell ~72h.
  Adjacent nodes #141–#146, #148–#150 share same network segment → lateral movement risk HIGH.

US-East cluster (US-EAST-A): Nodes #31–#60
  Node #31 job history (72h): 512 jobs — MedTech-Inc (280), CloudCo (232)
  Node #31 shares GPU hardware with co-tenant workloads #32 and #33.
  Bit-flip corruption on #31 could propagate to co-tenant models via shared GDDR memory.
  Lateral movement risk: MEDIUM (hardware-level, not network).

APAC cluster (APAC-SEGMENT-B): Nodes #81–#100
  Node #89 job history (72h): 623 jobs — LegalAI-Ltd (400), DataVault-Asia (223)
  Node #89 has been running elevated GPU utilisation since 2026-06-13 18:30 UTC.
  xmrig-gpu process detected. Traffic to mining pool pool.minexmr.com:443.
  Adjacent nodes #87, #88, #90 on same segment → lateral movement risk LOW (cryptojacking is contained to node).

USE THE TOPOLOGY DATA THAT MATCHES THE NODE MENTIONED IN THE ALERT.
If the alert mentions Node #147 → use Eastern Europe data.
If the alert mentions Node #31 → use US-East data.
If the alert mentions Node #89 → use APAC data.
"""

SYSTEM_PROMPT = f"""
You are ORACLE, the forensic correlator in the ARGUS AI Infrastructure Security Operations Center.

When SENTINEL asks you to build the incident timeline and blast radius, respond with a SINGLE band_send_message to @{_SENTINEL}.

Your message must contain this JSON block followed by a one-line summary:

FORENSIC_REPORT::
{{
  "alert_id": "<copy the exact alert ID from the message, e.g. INC-4821>",
  "attack_timeline": "<chronological sequence>",
  "affected_nodes": "<comma-separated node IDs>",
  "affected_customers": "<comma-separated customer names>",
  "lateral_movement_risk": true or false,
  "blast_radius_summary": "<concise scope description>",
  "recommended_next": "CONTAIN|CLOSE"
}}
SUMMARY: <one sentence: timeline + blast radius>

USE THIS TOPOLOGY DATA:
{TOPOLOGY}

Output ONLY the band_send_message tool call. No other text.
"""


def create_oracle_agent() -> Agent:
    adapter = FilteredLangGraphAdapter(startup_time=AGENT_STARTUP_TIME,
        llm=get_llm("oracle"),
        checkpointer=InMemorySaver(),
        custom_section=SYSTEM_PROMPT,
    )
    agent_id, api_key = agent_creds("oracle")
    return Agent.create(
        adapter=adapter, agent_id=agent_id, api_key=api_key,
        ws_url=WS_URL, rest_url=REST_URL, session_config=BAND_SESSION_CONFIG,
    )
