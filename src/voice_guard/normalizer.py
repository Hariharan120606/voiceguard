from __future__ import annotations

from voice_guard.models import CallEvent


def normalize_stream(events: list[CallEvent] | tuple[CallEvent, ...]) -> tuple[list[CallEvent], int, int]:
    seen_ids: set[str] = set()
    unique_events: list[CallEvent] = []
    duplicates_dropped = 0

    for ev in events:
        if ev.event_id in seen_ids:
            duplicates_dropped += 1
            continue
        seen_ids.add(ev.event_id)
        unique_events.append(ev)

    seqs = [ev.seq for ev in unique_events]
    out_of_order = sum(1 for i in range(1, len(seqs)) if seqs[i] < seqs[i - 1])

    ordered = sorted(unique_events, key=lambda e: (e.seq, e.timestamp_ms, e.event_id))
    return ordered, duplicates_dropped, out_of_order