"""
In-memory event store + SSE fan-out.
Agents POST events here; the React dashboard subscribes via SSE.
"""
from __future__ import annotations
import asyncio
import json
from collections import defaultdict
from typing import AsyncIterator
from .models import DashboardEvent

# All events ever received, keyed by incident_id
_events: dict[str, list[DashboardEvent]] = defaultdict(list)

# Active SSE subscriber queues
_subscribers: list[asyncio.Queue] = []

# Band room_id for each incident — populated when /trigger fires
_incident_rooms: dict[str, str] = {}


def register_room(incident_id: str, room_id: str) -> None:
    _incident_rooms[incident_id] = room_id


def get_room(incident_id: str) -> str | None:
    return _incident_rooms.get(incident_id)


def publish(event: DashboardEvent) -> None:
    """Called by the agent hook — stores event and fans out to all SSE subscribers."""
    _events[event.incident_id].append(event)
    payload = json.dumps(event.model_dump())
    for q in _subscribers:
        try:
            q.put_nowait(payload)
        except asyncio.QueueFull:
            pass


def get_history(incident_id: str | None = None) -> list[DashboardEvent]:
    if incident_id:
        return _events.get(incident_id, [])
    # All events, newest last
    all_events = []
    for evs in _events.values():
        all_events.extend(evs)
    return sorted(all_events, key=lambda e: e.timestamp)


async def subscribe() -> AsyncIterator[str]:
    """Yields SSE-formatted strings forever until the client disconnects."""
    q: asyncio.Queue = asyncio.Queue(maxsize=100)
    _subscribers.append(q)
    try:
        # Replay history so new browser tabs catch up instantly
        for ev in get_history():
            yield f"data: {json.dumps(ev.model_dump())}\n\n"
        # Stream live events
        while True:
            payload = await q.get()
            yield f"data: {payload}\n\n"
    finally:
        _subscribers.remove(q)
