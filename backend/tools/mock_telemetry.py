"""
Mock SIEM alert generator.
Produces realistic alerts for the Node #147 demo scenario and other test cases.
"""
from __future__ import annotations
import json
from datetime import datetime, timezone
from backend.schemas import SiemAlert


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


# ── Pre-built demo scenarios ──────────────────────────────────────────────────

DEMO_VOLT_TYPHOON = SiemAlert(
    alert_id="INC-4821",
    timestamp=_now(),
    source_ip="185.220.101.47",
    destination="Node #147 (Eastern Europe cluster)",
    event_type="INFERENCE_ANOMALY",
    raw_detail=(
        "Output divergence 3.2σ from baseline on identical inputs. "
        "Unexpected outbound TCP to 185.220.101.47 (Tor exit node) mid-inference. "
        "Memory allocation 340MB outside expected vLLM model footprint. "
        "Provider signature matches ReversingLabs campaign Q4-2025."
    ),
    provider_node="Node #147",
    provider_region="Eastern Europe",
)

DEMO_GPU_ROWHAMMER = SiemAlert(
    alert_id="INC-4822",
    timestamp=_now(),
    source_ip="10.0.0.0",
    destination="GPU Cluster A / Node #31",
    event_type="GPU_MEMORY_CORRUPTION",
    raw_detail=(
        "Bit-flip pattern detected in co-tenant GPU memory. "
        "Model output accuracy dropped 12% across 3 consecutive jobs. "
        "Pattern consistent with DRAM Rowhammer attack (USENIX 2025). "
        "Shared physical GPU with untrusted co-tenant workload ID wkl-99132."
    ),
    provider_node="Node #31",
    provider_region="US-East",
)

DEMO_CRYPTOJACKING = SiemAlert(
    alert_id="INC-4823",
    timestamp=_now(),
    source_ip="10.22.0.14",
    destination="Node #89 (APAC cluster)",
    event_type="GPU_UTILISATION_ANOMALY",
    raw_detail=(
        "GPU utilisation spiked to 98% during declared idle job. "
        "Unexpected process: xmrig-gpu spawned mid-inference session. "
        "Network traffic to known mining pool: pool.minexmr.com:443. "
        "Job wkl-77210 billing does not match actual compute used."
    ),
    provider_node="Node #89",
    provider_region="APAC",
)

FALSE_POSITIVE = SiemAlert(
    alert_id="INC-4824",
    timestamp=_now(),
    source_ip="10.0.1.5",
    destination="Node #12 (US-West cluster)",
    event_type="INFERENCE_ANOMALY",
    raw_detail=(
        "Output divergence 0.8σ from baseline. "
        "Slight memory overage within normal tolerance range. "
        "No unexpected network calls. Provider node healthy for 60 days."
    ),
    provider_node="Node #12",
    provider_region="US-West",
)

ALL_SCENARIOS = {
    "volt_typhoon": DEMO_VOLT_TYPHOON,
    "gpu_rowhammer": DEMO_GPU_ROWHAMMER,
    "cryptojacking": DEMO_CRYPTOJACKING,
    "false_positive": FALSE_POSITIVE,
}


def get_alert(scenario: str = "volt_typhoon") -> SiemAlert:
    return ALL_SCENARIOS[scenario]


def format_alert_for_band(alert: SiemAlert) -> str:
    """Human-readable alert string for posting into a Band room."""
    return (
        f"🚨 SIEM ALERT [{alert.alert_id}] | {alert.event_type}\n"
        f"Time      : {alert.timestamp}\n"
        f"Node      : {alert.provider_node} ({alert.provider_region})\n"
        f"Source IP : {alert.source_ip}\n"
        f"Detail    : {alert.raw_detail}"
    )


def alert_to_json(alert: SiemAlert) -> str:
    return json.dumps(alert.model_dump())
