"""Contract tests for the mock SIEM telemetry generator (backend/tools/mock_telemetry.py)."""
from __future__ import annotations

import json

import pytest

from backend.schemas import SiemAlert
from backend.tools.mock_telemetry import (
    ALL_SCENARIOS,
    alert_to_json,
    format_alert_for_band,
    get_alert,
)

SCENARIOS = ["volt_typhoon", "gpu_rowhammer", "cryptojacking", "false_positive"]


@pytest.mark.parametrize("name", SCENARIOS)
def test_scenario_registered(name):
    assert name in ALL_SCENARIOS


@pytest.mark.parametrize("name", SCENARIOS)
def test_get_alert_returns_siemalert(name):
    assert isinstance(get_alert(name), SiemAlert)


def test_unknown_scenario_raises():
    with pytest.raises(KeyError):
        get_alert("does-not-exist")


@pytest.mark.parametrize("name", SCENARIOS)
def test_format_includes_alert_id(name):
    alert = get_alert(name)
    assert alert.alert_id in format_alert_for_band(alert)


@pytest.mark.parametrize("name", SCENARIOS)
def test_alert_to_json_roundtrips(name):
    alert = get_alert(name)
    dumped = alert_to_json(alert)
    json.loads(dumped)  # must be valid JSON
    assert SiemAlert.model_validate_json(dumped) == alert
