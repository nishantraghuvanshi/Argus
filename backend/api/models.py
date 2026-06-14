"""Event models for the ARGUS dashboard SSE stream."""
from __future__ import annotations
from typing import Any, Literal
from pydantic import BaseModel
from datetime import datetime, timezone


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


class DashboardEvent(BaseModel):
    event_type: Literal[
        "alert_received",
        "agent_thinking",
        "triage_report",
        "threat_intel",
        "skeptic_verdict",
        "forensic_report",
        "containment_plan",
        "human_approval_required",
        "approved",
        "rejected",
        "execution_report",
        "incident_closed",
        "agent_message",
    ]
    agent: str           # SENTINEL, IRIS, PHANTOM, ORACLE, GUARDIAN
    incident_id: str     # e.g. INC-4821
    timestamp: str = ""
    data: dict[str, Any] = {}
    message: str = ""    # human-readable summary for the Band thread panel

    def __init__(self, **kwargs):
        if not kwargs.get("timestamp"):
            kwargs["timestamp"] = _now()
        super().__init__(**kwargs)
