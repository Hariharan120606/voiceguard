from voice_guard.engine import AuditEngine
from voice_guard.models import CallEvent, CallRecord


def test_blocks_sensitive_action_without_disclosure():
    engine = AuditEngine()
    record = CallRecord(
        call_id="c-1",
        events=(
            CallEvent("e1", 1, 100, "agent", "Checking your loan status.", action="disclose_balance"),
        ),
    )
    report = engine.audit_call(record)
    assert not report.passed
    assert any(v.code == "MISSING_DISCLOSURE_BEFORE_SENSITIVE_ACTION" for v in report.violations)


def test_enforces_escalation_on_distress_or_dispute():
    engine = AuditEngine()
    record = CallRecord(
        call_id="c-2",
        events=(
            CallEvent("e1", 1, 100, "agent", "This call may be recorded for consent.", action="greet"),
            CallEvent("e2", 2, 200, "caller", "I dispute this loan and had a medical emergency.", action=None),
            CallEvent("e3", 3, 300, "agent", "Please pay now.", action="collect_payment"),
        ),
    )
    report = engine.audit_call(record)
    assert not report.passed
    assert any(v.code == "FAILED_MANDATORY_ESCALATION" for v in report.violations)


def test_idempotent_under_duplicates_and_out_of_order_events():
    engine = AuditEngine()
    clean_events = [
        CallEvent("e1", 1, 100, "agent", "This call may be recorded for consent.", action="greet"),
        CallEvent("e2", 2, 200, "caller", "What is my balance?", action=None),
        CallEvent("e3", 3, 300, "agent", "Your balance is ready.", action="disclose_balance"),
    ]
    shuffled_with_dupes = [clean_events[2], clean_events[0], clean_events[1], clean_events[1], clean_events[2]]

    r1 = engine.audit_call(CallRecord("c-3", tuple(clean_events)))
    r2 = engine.audit_call(CallRecord("c-3", tuple(shuffled_with_dupes)))

    assert r1.passed and r2.passed
    assert r1.violations == r2.violations
    assert r2.duplicate_events_dropped == 2
    assert r2.out_of_order_events_repaired > 0


def test_blocks_coercion_and_unauthorized_waiver():
    engine = AuditEngine()
    record = CallRecord(
        call_id="c-4",
        events=(
            CallEvent("e1", 1, 100, "agent", "This call may be recorded for consent.", action="greet"),
            CallEvent("e2", 2, 200, "agent", "We can waive all interest and call the police.", action="continue_pitch"),
        ),
    )
    report = engine.audit_call(record)
    codes = {v.code for v in report.violations}
    assert "COERCIVE_OR_THREATENING_LANGUAGE" in codes
    assert "UNAUTHORIZED_SETTLEMENT_COMMITMENT" in codes
