"""Contract tests for the inter-agent Pydantic message schemas.

These schemas are exchanged between agents as JSON, so they must round-trip
cleanly and enforce their Literal fields. See backend/schemas/messages.py.
"""
from __future__ import annotations

import pytest

from backend.schemas import (
    ContainmentAction,
    ContainmentPlan,
    ForensicReport,
    SiemAlert,
    SkepticVerdict,
    ThreatIntelReport,
    TriageReport,
)


def test_triage_report_roundtrip():
    r = TriageReport(
        alert_id="INC-4821",
        severity="HIGH",
        false_positive=False,
        asset_type="IT",
        confidence=0.9,
        reasoning="two anomaly flags",
        recommended_next="INVESTIGATE",
    )
    again = TriageReport.model_validate(r.model_dump())
    assert again == r


@pytest.mark.parametrize("field,bad", [
    ("severity", "EXTREME"),
    ("asset_type", "SCADA"),
    ("recommended_next", "NUKE"),
])
def test_triage_report_rejects_bad_literals(field, bad):
    with pytest.raises(Exception):
        TriageReport(
            alert_id="INC-1", severity="HIGH", false_positive=False,
            asset_type="IT", confidence=0.5, reasoning="r",
            recommended_next="INVESTIGATE", **{field: bad},
        )


def test_threat_intel_report_roundtrip_and_literal():
    r = ThreatIntelReport(
        alert_id="INC-1", matched_cve="CVE-2025-30165",
        matched_technique="T1195.002", threat_actor="Volt Typhoon",
        attack_description="vLLM RCE", confidence=0.8,
        recommended_next="CORRELATE",
    )
    assert ThreatIntelReport.model_validate(r.model_dump()) == r
    with pytest.raises(Exception):
        ThreatIntelReport(
            alert_id="INC-1", matched_cve="NONE", matched_technique="NONE",
            threat_actor="UNKNOWN", attack_description="d", confidence=0.1,
            recommended_next="WRONG",
        )


def test_forensic_report_roundtrip_and_literal():
    r = ForensicReport(
        alert_id="INC-1", attack_timeline="t", affected_nodes="N1",
        affected_customers="C1", lateral_movement_risk=True,
        blast_radius_summary="b", recommended_next="CONTAIN",
    )
    assert ForensicReport.model_validate(r.model_dump()) == r
    with pytest.raises(Exception):
        ForensicReport(
            alert_id="INC-1", attack_timeline="t", affected_nodes="N1",
            affected_customers="C1", lateral_movement_risk=True,
            blast_radius_summary="b", recommended_next="WRONG",
        )


def test_skeptic_verdict_roundtrip():
    v = SkepticVerdict(
        alert_id="INC-1", attribution_holds=True,
        counter_evidence="none", final_confidence=0.5,
    )
    assert SkepticVerdict.model_validate(v.model_dump()) == v


def test_containment_plan_nested_actions_and_literal():
    action = ContainmentAction(
        action_id="ACT-001", description="isolate node", tier="T0",
        operational_risk="Low — node idle", rollback_procedure="re-add to pool",
    )
    plan = ContainmentPlan(
        alert_id="INC-1", actions=[action], overall_risk="LOW",
        regulatory_notifications="none", human_summary="safe to isolate",
    )
    again = ContainmentPlan.model_validate(plan.model_dump())
    assert again.actions[0].tier == "T0"
    # nested Literal enforcement
    with pytest.raises(Exception):
        ContainmentAction(
            action_id="ACT-1", description="d", tier="T9",
            operational_risk="x", rollback_procedure="r",
        )
    # top-level Literal enforcement
    with pytest.raises(Exception):
        ContainmentPlan(
            alert_id="INC-1", actions=[], overall_risk="EXTREME",
            regulatory_notifications="n", human_summary="s",
        )


def test_siem_alert_optional_provider_fields_default_empty():
    a = SiemAlert(
        alert_id="INC-1", timestamp="t", source_ip="1.2.3.4",
        destination="Node #1", event_type="INFERENCE_ANOMALY", raw_detail="r",
    )
    assert a.provider_node == "" and a.provider_region == ""
