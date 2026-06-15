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
_JSON_BLOCK_PATTERN = re.compile(r'\{[^{}]*(?:\{[^{}]*\}[^{}]*)?\}', re.DOTALL)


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


def _try_emit(content: str) -> None:
    """Parse content for a structured keyword and emit asynchronously."""
    for keyword, (event_type, agent) in _KEYWORD_TO_EVENT.items():
        if keyword in content:
            # Extract alert_id
            m = _ALERT_ID_PATTERN.search(content)
            incident_id = m.group(1) if m else "UNKNOWN"
            # Extract JSON block
            json_start = content.find(keyword) + len(keyword)
            json_str = content[json_start:].strip()
            try:
                # Find the JSON object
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
            # Extract summary line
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
        # {room_id: set of "KEYWORD::alert_id"} — dedup store per room
        self._seen: dict[str, set[str]] = defaultdict(set)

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
                _try_emit(content)   # fire dashboard event (non-blocking)
                break  # only one keyword per message

        # ── Fresh, unique message — delegate to LangGraph ─────────────────
        await super().on_message(
            msg,
            tools,
            history,
            participants_msg,
            contacts_msg,
            is_session_bootstrap=is_session_bootstrap,
            room_id=room_id,
        )
