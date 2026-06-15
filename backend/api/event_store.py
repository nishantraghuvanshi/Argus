"""
SQLite-backed event store + in-memory SSE fan-out.

Events and room mappings are persisted to SQLite so a process restart
(e.g. API crash) doesn't lose the investigation history. Subscriber queues
stay in-memory — they are runtime state, not stored data.

Set DB_PATH env var to change the database location (default: events.db
in the working directory). In production with a mounted volume, set
DB_PATH=/data/events.db so data survives container restarts.
"""
from __future__ import annotations
import asyncio
import json
import os
import sqlite3
from typing import AsyncIterator
from .models import DashboardEvent

_DB_PATH = os.getenv("DB_PATH", "events.db")

# Single connection with WAL mode — safe for single-threaded asyncio use.
_conn = sqlite3.connect(_DB_PATH, check_same_thread=False)
_conn.execute("PRAGMA journal_mode=WAL")
_conn.execute("PRAGMA synchronous=NORMAL")
_conn.executescript("""
    CREATE TABLE IF NOT EXISTS events (
        id           INTEGER PRIMARY KEY AUTOINCREMENT,
        event_type   TEXT    NOT NULL,
        agent        TEXT    NOT NULL,
        incident_id  TEXT    NOT NULL,
        timestamp    TEXT    NOT NULL,
        data         TEXT    NOT NULL DEFAULT '{}',
        message      TEXT    NOT NULL DEFAULT ''
    );
    CREATE INDEX IF NOT EXISTS idx_events_incident ON events(incident_id);

    CREATE TABLE IF NOT EXISTS incident_rooms (
        incident_id  TEXT PRIMARY KEY,
        room_id      TEXT NOT NULL
    );
""")
_conn.commit()

# Active SSE subscriber queues (runtime only — never persisted)
_subscribers: list[asyncio.Queue] = []


def publish(event: DashboardEvent) -> None:
    """Persist event to SQLite and fan out to all active SSE subscribers."""
    _conn.execute(
        "INSERT INTO events (event_type, agent, incident_id, timestamp, data, message) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        (
            event.event_type, event.agent, event.incident_id,
            event.timestamp, json.dumps(event.data), event.message,
        ),
    )
    _conn.commit()
    payload = json.dumps(event.model_dump())
    for q in _subscribers:
        try:
            q.put_nowait(payload)
        except asyncio.QueueFull:
            pass


def get_history(incident_id: str | None = None) -> list[DashboardEvent]:
    if incident_id:
        rows = _conn.execute(
            "SELECT event_type, agent, incident_id, timestamp, data, message "
            "FROM events WHERE incident_id = ? ORDER BY id",
            (incident_id,),
        ).fetchall()
    else:
        rows = _conn.execute(
            "SELECT event_type, agent, incident_id, timestamp, data, message "
            "FROM events ORDER BY id"
        ).fetchall()
    return [
        DashboardEvent(
            event_type=r[0], agent=r[1], incident_id=r[2],
            timestamp=r[3], data=json.loads(r[4]), message=r[5],
        )
        for r in rows
    ]


def delete_incident(incident_id: str) -> None:
    """Remove all data for a single incident — events and room mapping."""
    _conn.execute("DELETE FROM events WHERE incident_id = ?", (incident_id,))
    _conn.execute("DELETE FROM incident_rooms WHERE incident_id = ?", (incident_id,))
    _conn.commit()


def register_room(incident_id: str, room_id: str) -> None:
    _conn.execute(
        "INSERT OR REPLACE INTO incident_rooms (incident_id, room_id) VALUES (?, ?)",
        (incident_id, room_id),
    )
    _conn.commit()


def get_room(incident_id: str) -> str | None:
    row = _conn.execute(
        "SELECT room_id FROM incident_rooms WHERE incident_id = ?",
        (incident_id,),
    ).fetchone()
    return row[0] if row else None


async def subscribe() -> AsyncIterator[str]:
    """Yields SSE-formatted strings. Replays full history on connect,
    then streams live events until the client disconnects."""
    q: asyncio.Queue = asyncio.Queue(maxsize=100)
    _subscribers.append(q)
    try:
        for ev in get_history():
            yield f"data: {json.dumps(ev.model_dump())}\n\n"
        while True:
            payload = await q.get()
            yield f"data: {payload}\n\n"
    finally:
        _subscribers.remove(q)
