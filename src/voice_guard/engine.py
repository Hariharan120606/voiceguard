from __future__ import annotations

from voice_guard.invariants import ConversationState, evaluate_event
from voice_guard.models import AuditReport, CallRecord, Violation
from voice_guard.normalizer import normalize_stream


class AuditEngine:
    def __init__(self, fail_fast: bool = False) -> None:
        self.fail_fast = fail_fast

    def audit_call(self, record: CallRecord) -> AuditReport:
        ordered_events, dupes_dropped, out_of_order = normalize_stream(record.events)
        state = ConversationState(disclosure_given=record.consent_already_on_file)
        violations: list[Violation] = []

        for event in ordered_events:
            ev_violations = evaluate_event(event, state)
            if ev_violations:
                violations.extend(ev_violations)
                if self.fail_fast and any(v.severity == "critical" for v in ev_violations):
                    break

        return AuditReport(
            call_id=record.call_id,
            passed=len(violations) == 0,
            violations=tuple(violations),
            processed_events=len(ordered_events),
            duplicate_events_dropped=dupes_dropped,
            out_of_order_events_repaired=out_of_order,
        )

    def audit_batch(self, records: list[CallRecord]) -> list[AuditReport]:
        return [self.audit_call(rec) for rec in records]
