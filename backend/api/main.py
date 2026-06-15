"""
ARGUS FastAPI dashboard backend.
Run alongside the agents:  uv run python -m backend.api.main
Default port: 8000
"""
from __future__ import annotations
import logging
import os
import aiohttp
from fastapi import FastAPI, Request, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from dotenv import load_dotenv

load_dotenv()

from .models import DashboardEvent
from .event_store import publish, get_history, subscribe, register_room, get_room, delete_incident

# ── Band base URL (stable, read once) ────────────────────────────────────────
_BAND_REST = os.getenv("THENVOI_REST_URL", "https://app.band.ai/")


def _agent_cfg(name: str) -> dict[str, str]:
    """Return agent credentials from env vars, falling back to agent_config.yaml.
    Env vars: <NAME>_AGENT_ID, <NAME>_API_KEY, <NAME>_HANDLE.
    """
    import yaml as _yaml
    from pathlib import Path

    prefix = name.upper()
    agent_id = os.getenv(f"{prefix}_AGENT_ID")
    api_key  = os.getenv(f"{prefix}_API_KEY")
    handle   = os.getenv(f"{prefix}_HANDLE", "")

    if agent_id and api_key:
        return {"agent_id": agent_id, "api_key": api_key, "handle": handle.lstrip("@")}

    # Fallback: local agent_config.yaml (dev only)
    cfg_path = Path(__file__).resolve().parents[2] / "agent_config.yaml"
    if cfg_path.exists():
        with open(cfg_path) as f:
            cfg = _yaml.safe_load(f) or {}
        if name in cfg:
            return {
                "agent_id": cfg[name]["agent_id"],
                "api_key":  cfg[name]["api_key"],
                "handle":   cfg[name]["handle"].lstrip("@"),
            }

    raise RuntimeError(
        f"No credentials for agent '{name}'. "
        f"Set {prefix}_AGENT_ID, {prefix}_API_KEY, {prefix}_HANDLE env vars."
    )

# Pre-built alert payloads
_SCENARIOS = {
    "volt_typhoon": (
        "INC-4821",
        "🚨 SIEM ALERT [INC-4821] | INFERENCE_ANOMALY\n"
        "Time      : 2026-06-13T20:00:00Z\n"
        "Node      : Node #147 (Eastern Europe)\n"
        "Source IP : 185.220.101.47\n"
        "Detail    : Output divergence 3.2σ from baseline on identical inputs. "
        "Unexpected outbound TCP to 185.220.101.47 (Tor exit node) mid-inference. "
        "Memory allocation 340MB outside expected vLLM model footprint. "
        "Provider signature matches ReversingLabs campaign Q4-2025."
    ),
    "gpu_rowhammer": (
        "INC-4822",
        "🚨 SIEM ALERT [INC-4822] | GPU_MEMORY_CORRUPTION\n"
        "Time      : 2026-06-13T20:05:00Z\n"
        "Node      : Node #31 (US-East cluster)\n"
        "Source IP : 10.0.0.0\n"
        "Detail    : Bit-flip pattern detected in co-tenant GPU memory. "
        "Model output accuracy dropped 12% across 3 consecutive jobs. "
        "Pattern consistent with DRAM Rowhammer attack (USENIX 2025)."
    ),
    "cryptojacking": (
        "INC-4823",
        "🚨 SIEM ALERT [INC-4823] | GPU_UTILISATION_ANOMALY\n"
        "Time      : 2026-06-13T20:10:00Z\n"
        "Node      : Node #89 (APAC cluster)\n"
        "Source IP : 10.22.0.14\n"
        "Detail    : GPU utilisation spiked to 98% during declared idle job. "
        "Unexpected process: xmrig-gpu spawned mid-inference. "
        "Network traffic to known mining pool: pool.minexmr.com:443."
    ),
    "false_positive": (
        "INC-4824",
        "🚨 SIEM ALERT [INC-4824] | INFERENCE_ANOMALY\n"
        "Time      : 2026-06-13T20:15:00Z\n"
        "Node      : Node #12 (US-West cluster)\n"
        "Source IP : 10.0.1.5\n"
        "Detail    : Output divergence 0.8σ from baseline. "
        "Slight memory overage within normal tolerance. No unexpected network calls. "
        "Provider node healthy for 60 days."
    ),
}

log = logging.getLogger(__name__)

app = FastAPI(title="ARGUS Dashboard API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Root ─────────────────────────────────────────────────────────────────────

@app.get("/")
async def root():
    return {"service": "ARGUS SOC API", "status": "ok", "docs": "/docs"}


# ── SSE stream ────────────────────────────────────────────────────────────────

@app.get("/stream")
async def stream(request: Request):
    """Server-Sent Events — React dashboard subscribes here."""
    async def generator():
        async for chunk in subscribe():
            if await request.is_disconnected():
                break
            yield chunk

    return StreamingResponse(
        generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )


# ── Event ingestion ───────────────────────────────────────────────────────────

@app.post("/events")
async def post_event(event: DashboardEvent):
    """Agents post structured events here."""
    publish(event)
    return {"ok": True}


# ── Human approval ────────────────────────────────────────────────────────────

class ApprovalPayload(BaseModel):
    incident_id: str
    decision: str   # "APPROVE" or "REJECT"


@app.post("/approve")
async def approve(payload: ApprovalPayload):
    """Called when human clicks APPROVE or REJECT on the dashboard.
    Publishes a local dashboard event AND sends the decision into the Band room
    so SENTINEL can route GUARDIAN to execute or stand down.
    """
    event = DashboardEvent(
        event_type="approved" if payload.decision == "APPROVE" else "rejected",
        agent="HUMAN",
        incident_id=payload.incident_id,
        message=f"Human analyst {payload.decision}D the containment plan.",
        data={"decision": payload.decision},
    )
    publish(event)

    # Send the decision into the Band room so agents can act on it
    room_id = get_room(payload.incident_id)
    if not room_id:
        log.warning("No Band room found for incident %s — skipping Band notification", payload.incident_id)
        return {"ok": True, "band_notified": False}

    skeptic  = _agent_cfg("skeptic")
    sentinel = _agent_cfg("sentinel")
    trigger_key     = skeptic["api_key"]
    sentinel_id     = sentinel["agent_id"]
    sentinel_handle = sentinel["handle"]

    if payload.decision == "APPROVE":
        content = (
            f"HUMAN APPROVED the containment plan for incident {payload.incident_id}. "
            f"Execute all containment actions now."
        )
    else:
        content = (
            f"HUMAN REJECTED the containment plan for incident {payload.incident_id}. "
            f"Do not execute. Incident remains open. Stand down."
        )

    base = _BAND_REST.rstrip("/")
    headers = {"X-API-Key": trigger_key, "Content-Type": "application/json"}

    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(
                f"{base}/api/v1/agent/chats/{room_id}/messages",
                json={
                    "message": {
                        "content": content,
                        "mentions": [{"id": sentinel_id, "handle": sentinel_handle}],
                    }
                },
                headers=headers,
            ) as r:
                body = await r.text()
                log.info("Human decision sent to Band → %s: %s", r.status, body[:200])
                if r.status not in (200, 201):
                    log.warning("Band rejected human decision message (HTTP %s): %s", r.status, body[:300])
    except Exception as e:
        log.warning("Failed to send human decision to Band: %s", e)

    return {"ok": True, "band_notified": room_id is not None}


# ── History ───────────────────────────────────────────────────────────────────

@app.get("/history")
async def history(incident_id: str | None = None):
    return [e.model_dump() for e in get_history(incident_id)]


@app.delete("/incidents/{incident_id}")
async def remove_incident(incident_id: str):
    """Delete all data for a single incident — events and room mapping.
    Called when the analyst clicks × on an incident tab.
    """
    delete_incident(incident_id)
    return {"ok": True, "deleted": incident_id}


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.get("/debug/env")
async def debug_env():
    """Check which credentials the server can see — safe to call during dev."""
    agents = ["sentinel", "iris", "phantom", "oracle", "guardian", "skeptic"]
    agent_status = {}
    for a in agents:
        p = a.upper()
        has_id  = bool(os.getenv(f"{p}_AGENT_ID"))
        has_key = bool(os.getenv(f"{p}_API_KEY"))
        has_hdl = bool(os.getenv(f"{p}_HANDLE"))
        agent_status[a] = "OK" if (has_id and has_key and has_hdl) else f"MISSING({'+'.join(k for k,v in [('ID',has_id),('KEY',has_key),('HDL',has_hdl)] if not v)})"
    return {
        "LLM_PROVIDER":        os.getenv("LLM_PROVIDER", "MISSING"),
        "GROQ_API_KEY":        "SET" if os.getenv("GROQ_API_KEY") else "MISSING",
        "FEATHERLESS_API_KEY": "SET" if os.getenv("FEATHERLESS_API_KEY") else "MISSING",
        "AIML_API_KEY":        "SET" if os.getenv("AIML_API_KEY") else "MISSING",
        "agents":              agent_status,
    }


# ── Alert trigger ─────────────────────────────────────────────────────────────

class TriggerPayload(BaseModel):
    scenario: str  # "volt_typhoon" | "gpu_rowhammer" | "cryptojacking" | "false_positive"


@app.post("/trigger")
async def trigger_alert(payload: TriggerPayload):
    """
    Uses SKEPTIC agent credentials (Agent API — no Enterprise plan required)
    to create a Band room, add SENTINEL, and fire the selected demo alert.
    The Human API requires Enterprise; the Agent API does not.
    """
    import json as _json

    if payload.scenario not in _SCENARIOS:
        raise HTTPException(400, f"Unknown scenario. Choose: {list(_SCENARIOS)}")

    skeptic  = _agent_cfg("skeptic")
    sentinel = _agent_cfg("sentinel")
    trigger_key     = skeptic["api_key"]
    sentinel_id     = sentinel["agent_id"]
    sentinel_handle = sentinel["handle"]

    incident_id, alert_text = _SCENARIOS[payload.scenario]
    # Agent API uses same X-API-Key header as agent connections
    headers = {
        "X-API-Key": trigger_key,
        "Content-Type": "application/json",
    }
    base = _BAND_REST.rstrip("/")

    async with aiohttp.ClientSession() as session:
        # 1. Create a room (Agent API endpoint)
        async with session.post(
            f"{base}/api/v1/agent/chats",
            json={"chat": {"title": f"ARGUS-{incident_id}"}},
            headers=headers,
        ) as r:
            body = await r.text()
            log.info("Create room → %s: %s", r.status, body[:300])
            if r.status not in (200, 201):
                raise HTTPException(r.status, f"Band error creating room (HTTP {r.status}): {body[:400]}")
            room = _json.loads(body)
            room_id = room["data"]["id"]
            register_room(incident_id, room_id)

        # 2. Add SENTINEL to the room (Agent API endpoint)
        async with session.post(
            f"{base}/api/v1/agent/chats/{room_id}/participants",
            json={"participant": {"participant_id": sentinel_id}},
            headers=headers,
        ) as r:
            body2 = await r.text()
            log.info("Add SENTINEL → %s: %s", r.status, body2[:200])
            if r.status not in (200, 201):
                raise HTTPException(r.status, f"Band error adding SENTINEL (HTTP {r.status}): {body2[:400]}")

        # 3. Send the alert mentioning SENTINEL (Agent API endpoint)
        async with session.post(
            f"{base}/api/v1/agent/chats/{room_id}/messages",
            json={
                "message": {
                    "content": alert_text,
                    "mentions": [{"id": sentinel_id, "handle": sentinel_handle}],
                }
            },
            headers=headers,
        ) as r:
            body3 = await r.text()
            log.info("Send alert → %s: %s", r.status, body3[:200])
            if r.status not in (200, 201):
                raise HTTPException(r.status, f"Band error sending alert (HTTP {r.status}): {body3[:400]}")

    # Extract the "Detail :" line from the alert text for the dashboard feed
    _detail_marker = "Detail    : "
    _detail_pos = alert_text.find(_detail_marker)
    _detail = alert_text[_detail_pos + len(_detail_marker):].strip() if _detail_pos >= 0 else ""

    # Extract the node line too
    _node_marker = "Node      : "
    _node_pos = alert_text.find(_node_marker)
    _node_end = alert_text.find("\n", _node_pos) if _node_pos >= 0 else -1
    _node = alert_text[_node_pos + len(_node_marker):_node_end].strip() if _node_pos >= 0 else ""

    # Emit a dashboard event so the alert feed populates immediately
    publish(DashboardEvent(
        event_type="alert_received",
        agent="SIEM",
        incident_id=incident_id,
        message=f"Alert fired: {payload.scenario}",
        data={"scenario": payload.scenario, "detail": _detail, "node": _node},
    ))

    return {"ok": True, "incident_id": incident_id, "room_id": room_id}


@app.get("/scenarios")
async def list_scenarios():
    return list(_SCENARIOS.keys())


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "backend.api.main:app",
        host="0.0.0.0",
        port=int(os.getenv("PORT", "8000")),
        reload=False,
    )
