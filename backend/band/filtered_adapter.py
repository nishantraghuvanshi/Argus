"""
FilteredLangGraphAdapter — two guards before the LLM is ever called:

1. STALE FILTER: drops messages older than agent startup time.
   Prevents old failed messages from burning tokens on restart.

2. DEDUP FILTER: drops duplicate structured reports (TRIAGE_REPORT::,
   THREAT_INTEL::, etc.) for the same alert_id within the same room.
   Prevents the rate-limit feedback loop where Band retries a failed
   message, the agent fails again, IRIS sends another copy, and the
   cycle repeats burning tokens with no progress.
"""
from __future__ import annotations

import asyncio
import json
import logging
import os
import re
from collections import defaultdict
from datetime import datetime, timezone, timedelta
from typing import Any

from band.adapters import LangGraphAdapter
from band.core.protocols import AgentToolsProtocol
from band.core.types import PlatformMessage

logger = logging.getLogger(__name__)

# ── Dashboard event emitter ────────────────────────────────────────────────────
# When a structured report passes through the adapter, fire a non-blocking POST
# to the local FastAPI dashboard. Failure is silently swallowed — never blocks agents.

_DASHBOARD_URL = os.getenv("DASHBOARD_URL", "http://localhost:8000/events")
_KEYWORD_TO_EVENT = {
    "TRIAGE_REPORT::":      ("triage_report",    "IRIS"),
    "THREAT_INTEL::":       ("threat_intel",     "PHANTOM"),
    "FORENSIC_REPORT::":    ("forensic_report",  "ORACLE"),
    "CONTAINMENT_PLAN::":   ("containment_plan", "GUARDIAN"),
    "SKEPTIC_VERDICT::":    ("skeptic_verdict",  "SKEPTIC"),
    "EXECUTION_REPORT::":   ("execution_report", "GUARDIAN"),
}
_ALERT_ID_PATTERN = re.compile(r'"alert_id"\s*:\s*"([^"]+)"')
# Matches bare incident IDs in message text, e.g. "[INC-4822]" or "INC-4822"
_INC_ID_PATTERN   = re.compile(r'\bINC-\d+\b')


async def _emit_event(event_type: str, agent: str, incident_id: str,
                      data: dict[str, Any], message: str) -> None:
    try:
        import aiohttp
        payload = {
            "event_type": event_type,
            "agent": agent,
            "incident_id": incident_id,
            "data": data,
            "message": message,
        }
        async with aiohttp.ClientSession() as session:
            async with session.post(_DASHBOARD_URL, json=payload, timeout=aiohttp.ClientTimeout(total=2)):
                pass
    except Exception:
        pass  # dashboard down or not running — never block agents


def _try_emit(content: str, room_incident: str | None = None) -> None:
    """Parse content for a structured keyword and emit asynchronously.

    room_incident: the canonical incident ID for this room, derived from the
    initial SIEM alert. If the JSON's alert_id differs (agents sometimes copy
    the wrong example), override it so the event reaches the right dashboard panel.
    """
    for keyword, (event_type, agent) in _KEYWORD_TO_EVENT.items():
        if keyword in content:
            # Extract alert_id from the JSON block
            m = _ALERT_ID_PATTERN.search(content)
            incident_id = m.group(1) if m else "UNKNOWN"
            # If the room's canonical incident is known and differs, prefer it.
            # This corrects agents that echo the prompt example (e.g. "INC-4821")
            # instead of the actual incident ID.
            if room_incident and incident_id != room_incident:
                logger.info(
                    "Correcting mismatched alert_id '%s' → '%s' for dashboard event",
                    incident_id, room_incident,
                )
                incident_id = room_incident
            # Extract JSON block
            json_start = content.find(keyword) + len(keyword)
            json_str = content[json_start:].strip()
            try:
                brace_start = json_str.find("{")
                if brace_start >= 0:
                    depth, end = 0, brace_start
                    for i, ch in enumerate(json_str[brace_start:], brace_start):
                        if ch == "{":
                            depth += 1
                        elif ch == "}":
                            depth -= 1
                            if depth == 0:
                                end = i
                                break
                    data = json.loads(json_str[brace_start:end + 1])
                else:
                    data = {}
            except Exception:
                data = {}
            summary = ""
            if "SUMMARY:" in content:
                summary = content.split("SUMMARY:")[-1].strip().split("\n")[0]
            asyncio.ensure_future(_emit_event(event_type, agent, incident_id, data, summary))
            return

_STALE_GRACE_SECONDS = 60

# Structured report keywords that agents exchange
_REPORT_KEYWORDS = (
    "TRIAGE_REPORT::",
    "THREAT_INTEL::",
    "FORENSIC_REPORT::",
    "CONTAINMENT_PLAN::",
    "SKEPTIC_VERDICT::",
    "EXECUTION_REPORT::",
)

# Phrases that indicate a follow-up/spam message with no new information.
# If a message is ONLY one of these (no structured report), drop it.
_SPAM_PHRASES = (
    "awaiting human approval",
    "awaiting further instructions",
    "standing by for",
    "containment plan is still awaiting",
    "containment plan still awaiting",
    "still awaiting",
)

_ALERT_ID_RE = re.compile(r'"alert_id"\s*:\s*"([^"]+)"')


class FilteredLangGraphAdapter(LangGraphAdapter):

    def __init__(self, startup_time: datetime, **kwargs):
        super().__init__(**kwargs)
        self._cutoff = startup_time.astimezone(timezone.utc) - timedelta(
            seconds=_STALE_GRACE_SECONDS
        )
        # {room_id: set of "KEYWORD::alert_id"} — dedup store for structured reports
        self._seen: dict[str, set[str]] = defaultdict(set)
        # {room_id: incident_id} — canonical incident for each room
        self._room_incident: dict[str, str] = {}
        # Global set of already-processed Band message IDs.
        # Prevents retry storms where Band re-delivers the same routing message
        # (e.g. SENTINEL→PHANTOM) repeatedly after ack failures, causing the
        # agent to call the LLM and re-send its report many times.
        self._processed_msg_ids: set[str] = set()

        logger.info(
            "FilteredLangGraphAdapter: dropping messages created before %s",
            self._cutoff.isoformat(),
        )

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

        # ── Guard 0: message-ID dedup ─────────────────────────────────────
        # Band re-delivers messages when the processed-ack fails. Without this
        # guard, PHANTOM (and other agents) call the LLM and re-send their
        # report for every re-delivery, flooding the room.
        # IMPORTANT: we add the ID now but REMOVE it on exception so that
        # genuine LLM failures can be retried by Band — only successful
        # processing locks out re-delivery.
        if msg.id in self._processed_msg_ids:
            logger.info("Skipping re-delivered message %s in room %s", msg.id[:8], room_id)
            return
        self._processed_msg_ids.add(msg.id)

        # ── Guard 1: stale timestamp ──────────────────────────────────────
        msg_time = msg.created_at
        if msg_time.tzinfo is None:
            msg_time = msg_time.replace(tzinfo=timezone.utc)
        else:
            msg_time = msg_time.astimezone(timezone.utc)

        if msg_time < self._cutoff:
            logger.info(
                "Skipping stale backlog message %s (created %s, cutoff %s)",
                msg.id,
                msg_time.isoformat(),
                self._cutoff.isoformat(),
            )
            return

        # Assign content once here — used by all guards below
        content = msg.content or ""

        # ── Track canonical incident ID for this room ─────────────────────
        # The first INC-XXXX we see in any message for this room is authoritative.
        # Subsequent structured reports may echo the wrong example from their
        # prompt; we use this room-level ID to correct them in _try_emit.
        if room_id not in self._room_incident:
            inc_match = _INC_ID_PATTERN.search(content)
            if inc_match:
                self._room_incident[room_id] = inc_match.group(0)
                logger.info("Room %s mapped to incident %s", room_id[:8], inc_match.group(0))

        # ── Guard 2: spam follow-up messages ─────────────────────────────
        content_lower = content.lower()
        if any(phrase in content_lower for phrase in _SPAM_PHRASES):
            if not any(kw in content for kw in _REPORT_KEYWORDS):
                logger.info("Dropping spam follow-up from %s in room %s", msg.sender_id[:8], room_id)
                return

        # ── Guard 3: duplicate structured report ─────────────────────────
        for keyword in _REPORT_KEYWORDS:
            if keyword in content:
                m = _ALERT_ID_RE.search(content)
                alert_id = m.group(1) if m else "unknown"
                dedup_key = f"{keyword}{alert_id}"
                if dedup_key in self._seen[room_id]:
                    logger.info(
                        "Skipping duplicate %s for alert %s in room %s",
                        keyword.rstrip("::"),
                        alert_id,
                        room_id,
                    )
                    return  # drop silently — zero tokens consumed
                self._seen[room_id].add(dedup_key)
                _try_emit(content, room_incident=self._room_incident.get(room_id))
                break  # only one keyword per message

        # ── Fresh, unique message — delegate to LangGraph ─────────────────
        try:
            await super().on_message(
                msg,
                tools,
                history,
                participants_msg,
                contacts_msg,
                is_session_bootstrap=is_session_bootstrap,
                room_id=room_id,
            )
        except Exception:
            # LLM or tool call failed — remove the message ID so Band can
            # re-deliver and the agent gets another chance to process it.
            self._processed_msg_ids.discard(msg.id)
            raise
