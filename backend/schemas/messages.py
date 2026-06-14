"""
Structured message schemas passed between ARGUS agents via Band send_event().
All fields are intentionally simple strings/numbers — no nested models —
so they serialise cleanly to JSON and back without ambiguity.
"""
from __future__ import annotations
from typing import Literal
from pydantic import BaseModel


# ── Inbound ───────────────────────────────────────────────────────────────────

class SiemAlert(BaseModel):
    """Raw alert fired by the SIEM simulator into SENTINEL."""
    alert_id: str
    timestamp: str
    source_ip: str
    destination: str
    event_type: str
    raw_detail: str
    provider_node: str = ""          # e.g. "Node #147"
    provider_region: str = ""        # e.g. "Eastern Europe"


# ── IRIS output ───────────────────────────────────────────────────────────────

class TriageReport(BaseModel):
    alert_id: str
    severity: Literal["CRITICAL", "HIGH", "MEDIUM", "LOW"]
    false_positive: bool
    asset_type: Literal["OT", "IT", "UNKNOWN"]
    confidence: float                # 0.0 – 1.0
    reasoning: str
    recommended_next: Literal["INVESTIGATE", "CLOSE"]


# ── PHANTOM output ────────────────────────────────────────────────────────────

class ThreatIntelReport(BaseModel):
    alert_id: str
    matched_cve: str                 # e.g. "CVE-2025-30165" or "NONE"
    matched_technique: str           # MITRE ATT&CK technique ID e.g. "T1195.002"
    threat_actor: str                # e.g. "Volt Typhoon" or "UNKNOWN"
    attack_description: str
    confidence: float
    recommended_next: Literal["CORRELATE", "CLOSE"]


# ── ORACLE output ─────────────────────────────────────────────────────────────

class ForensicReport(BaseModel):
    alert_id: str
    attack_timeline: str             # Human-readable timeline
    affected_nodes: str              # Comma-separated node IDs
    affected_customers: str          # Comma-separated customer IDs
    lateral_movement_risk: bool
    blast_radius_summary: str
    recommended_next: Literal["CONTAIN", "CLOSE"]


# ── GUARDIAN output ───────────────────────────────────────────────────────────

class ContainmentAction(BaseModel):
    action_id: str
    description: str
    tier: Literal["T0", "T1", "T2"]  # T0=auto, T1=panel, T2=human
    operational_risk: str            # e.g. "Low — node is idle"
    rollback_procedure: str


class ContainmentPlan(BaseModel):
    alert_id: str
    actions: list[ContainmentAction]
    overall_risk: Literal["LOW", "MEDIUM", "HIGH"]
    regulatory_notifications: str    # e.g. "SEC 4-day disclosure required"
    human_summary: str               # What the human analyst needs to read


# ── SKEPTIC output ────────────────────────────────────────────────────────────

class SkepticVerdict(BaseModel):
    alert_id: str
    attribution_holds: bool
    counter_evidence: str
    final_confidence: float
