"""
Phase 3 — Band hello-world verification.

HOW TO RUN:
  1. uv run python test_band.py
  2. Open band.ai in your browser
  3. Find the argus-sentinel agent and send it any message (e.g. "test")
  4. Watch this terminal — SENTINEL will create an incident room,
     add IRIS, and message it. IRIS will reply. You'll see:

     ✅  Phase 3 PASSED — SENTINEL ↔ IRIS handoff confirmed.

WHAT IT TESTS:
  - Both agents connect to Band over WebSocket
  - SENTINEL receives a message and uses Band tools (create_chatroom, add_participant, send_message)
  - IRIS receives SENTINEL's message and replies
  - Full Band coordination round-trip proven
"""

import asyncio
import os
import yaml
from dotenv import load_dotenv

load_dotenv()

REST_URL = os.getenv("THENVOI_REST_URL", "https://app.band.ai/")
WS_URL   = os.getenv("THENVOI_WS_URL",  "wss://app.band.ai/api/v1/socket/websocket")

with open("agent_config.yaml") as f:
    cfg = yaml.safe_load(f)

try:
    from band import Agent
    from band.core.simple_adapter import SimpleAdapter
    from band.core.protocols import AgentToolsProtocol
    from band.core.types import PlatformMessage
except ImportError as e:
    raise SystemExit(f"Import error: {e}\nRun: uv add 'band-sdk[langgraph]'")


# ── Shared event so IRIS can signal back to main ──────────────────────────────
iris_replied = asyncio.Event()


# ── IRIS adapter ──────────────────────────────────────────────────────────────
class IrisAdapter(SimpleAdapter):

    async def on_message(
        self,
        msg: PlatformMessage,
        tools: AgentToolsProtocol,
        history,
        participants_msg,
        contacts_msg,
        *,
        is_session_bootstrap: bool,
        room_id: str,
    ) -> None:
        print(f"\n[IRIS]  received in room {room_id}: {msg.content!r}")
        reply = "IRIS online ✓ — triage systems ready. Incident room confirmed."
        # Every send_message MUST include mentions — Band rejects without it.
        # Use sender_id to reply to whoever sent; Band resolves UUIDs too.
        await tools.send_message(reply, mentions=[msg.sender_id])
        print(f"[IRIS]  replied: {reply!r}")
        iris_replied.set()


# ── SENTINEL adapter ──────────────────────────────────────────────────────────
class SentinelAdapter(SimpleAdapter):

    def __init__(self, iris_agent_id: str, iris_handle: str):
        super().__init__()
        self.iris_agent_id = iris_agent_id
        self.iris_handle = iris_handle
        self.incident_created = False   # only create one room per test run

    async def on_message(
        self,
        msg: PlatformMessage,
        tools: AgentToolsProtocol,
        history,
        participants_msg,
        contacts_msg,
        *,
        is_session_bootstrap: bool,
        room_id: str,
    ) -> None:
        print(f"\n[SENTINEL]  received in room {room_id}: {msg.content!r}")

        # Only create the incident room once
        if self.incident_created:
            print("[SENTINEL]  incident room already created — ignoring duplicate message.")
            return

        self.incident_created = True

        # Step 1: ensure IRIS is in this room
        print(f"[SENTINEL]  adding IRIS to room...")
        await tools.add_participant(self.iris_agent_id)
        print("[SENTINEL]  IRIS added ✓")

        # Step 2: send message with explicit mentions parameter (no @ prefix)
        # Band routes messages via the mentions list, NOT content @-strings
        iris_mention = self.iris_handle.lstrip("@")   # "f20221052/argus-iris"
        test_alert = (
            "ARGUS INCIDENT TEST | Node #147 anomaly detected. "
            "Output divergence 3.2σ. Awaiting triage."
        )
        await tools.send_message(test_alert, mentions=[iris_mention])
        print(f"[SENTINEL]  alert sent to IRIS ✓")


# ── Run both agents concurrently ──────────────────────────────────────────────
async def main():
    iris_id = cfg["iris"]["agent_id"]

    iris_handle = cfg["iris"]["handle"]

    sentinel = Agent.create(
        adapter=SentinelAdapter(iris_agent_id=iris_id, iris_handle=iris_handle),
        agent_id=cfg["sentinel"]["agent_id"],
        api_key=cfg["sentinel"]["api_key"],
        ws_url=WS_URL,
        rest_url=REST_URL,
    )

    iris = Agent.create(
        adapter=IrisAdapter(),
        agent_id=cfg["iris"]["agent_id"],
        api_key=cfg["iris"]["api_key"],
        ws_url=WS_URL,
        rest_url=REST_URL,
    )

    print("Starting SENTINEL and IRIS...")
    print("─" * 60)

    async def run_sentinel():
        async with sentinel:
            print("[SENTINEL]  connected ✓ — waiting for trigger message from Band web UI")
            # Wait until IRIS has replied (then let sentinel finish)
            await iris_replied.wait()
            await asyncio.sleep(1)

    async def run_iris():
        async with iris:
            print("[IRIS]      connected ✓ — waiting for SENTINEL to create incident room")
            await iris_replied.wait()
            await asyncio.sleep(1)

    async def watchdog():
        """Print success/failure after IRIS replies or after timeout."""
        try:
            await asyncio.wait_for(iris_replied.wait(), timeout=120)
            print("\n" + "─" * 60)
            print("✅  Phase 3 PASSED — SENTINEL ↔ IRIS handoff through Band confirmed.")
            print("    Band foundation is proven. You can now build the real agents.")
            print("─" * 60 + "\n")
        except asyncio.TimeoutError:
            print("\n❌  Phase 3 TIMED OUT (120s).")
            print("    Did you send a message to SENTINEL from the Band web UI?")
            print("    Check: both agents show as Online in the Band dashboard.")

    print("\n⚡  ACTION REQUIRED:")
    print("    Open band.ai → find 'argus-sentinel' → send it any message (e.g. 'test')")
    print("    Then watch this terminal.\n")

    await asyncio.gather(
        run_sentinel(),
        run_iris(),
        watchdog(),
    )


if __name__ == "__main__":
    asyncio.run(main())
