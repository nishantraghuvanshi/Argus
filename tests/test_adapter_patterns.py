"""Contract tests for FilteredLangGraphAdapter's message-classification rules.

The adapter (backend/band/filtered_adapter.py) classifies agent messages with
module-level regexes and keyword maps before invoking the LLM. These tests pin
that classification so the inter-agent routing contract can't silently drift.

No network or Band connection is needed — only the module-level patterns.
"""
from __future__ import annotations

from backend.band.filtered_adapter import (
    _ALERT_ID_PATTERN,
    _INC_ID_PATTERN,
    _KEYWORD_TO_EVENT,
    _REPORT_KEYWORDS,
)


def test_inc_id_pattern_matches_bracketed_and_bare():
    assert _INC_ID_PATTERN.search("[INC-4821] alert").group(0) == "INC-4821"
    assert _INC_ID_PATTERN.search("incident INC-9001 here").group(0) == "INC-9001"


def test_inc_id_pattern_no_match():
    assert _INC_ID_PATTERN.search("no incident id") is None


def test_alert_id_pattern_extracts_from_json():
    m = _ALERT_ID_PATTERN.search('text {"alert_id": "INC-4821", "x": 1} more')
    assert m is not None
    assert m.group(1) == "INC-4821"


def test_every_event_keyword_is_a_report_keyword():
    """Every KEYWORD that maps a message to a dashboard event type must also be
    in _REPORT_KEYWORDS, otherwise the dedup guard in on_message never fires for
    it and duplicate reports would leak through to the LLM."""
    for keyword in _KEYWORD_TO_EVENT:
        assert keyword in _REPORT_KEYWORDS, f"{keyword!r} missing from _REPORT_KEYWORDS"
