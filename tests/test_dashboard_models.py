"""Contract tests for the dashboard SSE event model (backend/api/models.py)."""
from __future__ import annotations

import pytest

from backend.api.models import DashboardEvent


def test_timestamp_auto_set_to_iso():
    e = DashboardEvent(event_type="alert_received", agent="SIEM", incident_id="INC-1")
    assert e.timestamp  # auto-populated
    assert "T" in e.timestamp  # ISO 8601


def test_explicit_timestamp_is_kept():
    ts = "2026-01-01T00:00:00+00:00"
    e = DashboardEvent(
        event_type="agent_thinking", agent="IRIS",
        incident_id="INC-1", timestamp=ts,
    )
    assert e.timestamp == ts


def test_bad_event_type_rejected():
    with pytest.raises(Exception):
        DashboardEvent(event_type="not_a_real_event", agent="X", incident_id="INC-1")


def test_data_and_message_default_empty():
    e = DashboardEvent(event_type="incident_closed", agent="SENTINEL", incident_id="INC-1")
    assert e.data == {}
    assert e.message == ""
