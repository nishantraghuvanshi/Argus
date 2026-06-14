"""
Manual alert trigger — sends a demo SIEM alert to SENTINEL via Band web UI instructions.

Usage:  uv run python trigger_alert.py [scenario]

Scenarios: volt_typhoon (default), gpu_rowhammer, cryptojacking, false_positive

This script prints the formatted alert text. Copy it and send it to SENTINEL
in Band — or pipe it to the Band REST API once we wire that up.
"""
from __future__ import annotations
import sys
from backend.tools.mock_telemetry import get_alert, format_alert_for_band, ALL_SCENARIOS

scenario = sys.argv[1] if len(sys.argv) > 1 else "volt_typhoon"

if scenario not in ALL_SCENARIOS:
    print(f"Unknown scenario '{scenario}'. Choose from: {', '.join(ALL_SCENARIOS)}")
    sys.exit(1)

alert = get_alert(scenario)
formatted = format_alert_for_band(alert)

print(f"\n{'─'*60}")
print(f"SCENARIO: {scenario.upper()}")
print(f"{'─'*60}")
print(formatted)
print(f"{'─'*60}")
print("\n⚡  Copy the text above and send it to @argus-sentinel in Band.")
print("    All agents must be running: uv run python -m backend.main\n")
