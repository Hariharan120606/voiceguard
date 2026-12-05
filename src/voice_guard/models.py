from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal

Speaker = Literal["agent", "caller", "system"]
Severity = Literal["low", "medium", "high", "critical"]


@dataclass(frozen=True)
class CallEvent:
    event_id: str
    seq: int
    timestamp_ms: int
    speaker: Speaker
    text: str
    action: str | None = None
    metadata: dict[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class CallRecord:
    call_id: str
    events: tuple[CallEvent, ...]
    consent_already_on_file: bool = False


@dataclass(frozen=True)
class Violation:
    code: str
    severity: Severity
    seq: int
    message: str


@dataclass(frozen=True)
class AuditReport:
    call_id: str
    passed: bool
    violations: tuple[Violation, ...]
    processed_events: int
    duplicate_events_dropped: int
    out_of_order_events_repaired: int
