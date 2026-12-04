"""Validated event-envelope parsing and cursor-gap detection."""

from dataclasses import dataclass
from typing import Any

from intg_tesseract.state import TesseractState
from intg_tesseract.state_parser import parse_event_state


@dataclass(frozen=True)
class TesseractEventBatch:
    """One response from GET /api/events."""

    last: int
    state: TesseractState
    events: tuple[dict[str, Any], ...]
    gap_detected: bool = False


def parse_event_batch(payload: Any, previous_cursor: int | None = None) -> TesseractEventBatch:
    """Validate an event response and detect gaps in the retained event window.

    The response state is a complete current snapshot. It remains authoritative
    even when the 64-event retention window means intermediate events were lost.
    """
    if not isinstance(payload, dict):
        raise ValueError("Tesseract events response must be a JSON object")

    last = payload.get("last")
    if isinstance(last, bool) or not isinstance(last, int) or last < 0:
        raise ValueError("Tesseract events response 'last' must be a non-negative integer")

    raw_events = payload.get("events")
    if not isinstance(raw_events, list):
        raise ValueError("Tesseract events response 'events' must be a list")

    events: list[dict[str, Any]] = []
    event_ids: list[int] = []
    for event in raw_events:
        if not isinstance(event, dict):
            raise ValueError("Tesseract event records must be JSON objects")
        event_id = event.get("id")
        if isinstance(event_id, bool) or not isinstance(event_id, int) or event_id < 0:
            raise ValueError("Tesseract event record 'id' must be a non-negative integer")
        if event_ids and event_id <= event_ids[-1]:
            raise ValueError("Tesseract event IDs must be strictly increasing")
        event_ids.append(event_id)
        events.append(dict(event))

    if event_ids and event_ids[-1] > last:
        raise ValueError("Tesseract event ID cannot be greater than response 'last'")

    state = parse_event_state(payload.get("state"))

    gap_detected = False
    if previous_cursor is not None:
        if isinstance(previous_cursor, bool) or not isinstance(previous_cursor, int) or previous_cursor < 0:
            raise ValueError("Previous Tesseract event cursor must be a non-negative integer")
        new_ids = [event_id for event_id in event_ids if event_id > previous_cursor]
        if last < previous_cursor:
            gap_detected = True
        elif last > previous_cursor:
            gap_detected = (
                not new_ids
                or new_ids[0] != previous_cursor + 1
                or new_ids[-1] != last
                or any(
                    right != left + 1
                    for left, right in zip(new_ids, new_ids[1:], strict=False)
                )
            )

    return TesseractEventBatch(
        last=last,
        state=state,
        events=tuple(events),
        gap_detected=gap_detected,
    )
