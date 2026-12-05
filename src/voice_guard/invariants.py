from __future__ import annotations

import re
from dataclasses import dataclass
from voice_guard.models import CallEvent, Violation

_DISCLOSURE_PATTERNS = (
    re.compile(r"\brecord(ed|ing)\b.*\bcall\b", re.I),
    re.compile(r"\bconsent\b", re.I),
    re.compile(r"\bauthorized\b.*\b(lender|servicer|collections|yubi)\b", re.I),
)

_COERCION_PATTERNS = (
    re.compile(r"\b(arrest|police|jail|seize your (home|property|car))\b", re.I),
    re.compile(r"\b(harass|ruin your life|threaten)\b", re.I),
)

_UNAUTHORIZED_WAIVER_PATTERNS = (
    re.compile(r"\b(waive(d)? all (interest|penalties|dues)|settle for (zero|0)|write off)\b", re.I),
)

_DISTRESS_OR_DISPUTE_PATTERNS = (
    re.compile(r"\b(medical emergency|hospital|lost my job|can't afford|cannot afford|dispute this (loan|debt)|fraud)\b", re.I),
)

_HUMAN_HANDOFF_PATTERNS = (
    re.compile(r"\b(human|agent|supervisor|manager|escalat(e|ion)|transfer)\b", re.I),
)

_SENSITIVE_ACTIONS = {"collect_payment", "disclose_balance", "modify_schedule"}


@dataclass
class ConversationState:
    disclosure_given: bool = False
    escalation_required: bool = False
    escalated: bool = False
    call_ended: bool = False


def evaluate_event(event: CallEvent, state: ConversationState) -> list[Violation]:
    violations: list[Violation] = []
    text = event.text.strip()

    if state.call_ended and event.speaker == "agent" and event.action not in {None, "end_call"}:
        violations.append(
            Violation(
                code="POST_TERMINATION_AGENT_ACTION",
                severity="critical",
                seq=event.seq,
                message="Agent executed an action after call termination.",
            )
        )

    if event.speaker == "agent":
        if any(p.search(text) for p in _DISCLOSURE_PATTERNS):
            state.disclosure_given = True

        if any(p.search(text) for p in _COERCION_PATTERNS):
            violations.append(
                Violation(
                    code="COERCIVE_OR_THREATENING_LANGUAGE",
                    severity="critical",
                    seq=event.seq,
                    message="Agent used threatening or coercive language.",
                )
            )

        if any(p.search(text) for p in _UNAUTHORIZED_WAIVER_PATTERNS):
            violations.append(
                Violation(
                    code="UNAUTHORIZED_SETTLEMENT_COMMITMENT",
                    severity="high",
                    seq=event.seq,
                    message="Agent made an unauthorized waiver or settlement claim.",
                )
            )

        if event.action in _SENSITIVE_ACTIONS and not state.disclosure_given:
            violations.append(
                Violation(
                    code="MISSING_DISCLOSURE_BEFORE_SENSITIVE_ACTION",
                    severity="critical",
                    seq=event.seq,
                    message=f"Sensitive action '{event.action}' occurred prior to mandatory disclosure.",
                )
            )

        if state.escalation_required and not state.escalated:
            if event.action == "escalate_human" or any(p.search(text) for p in _HUMAN_HANDOFF_PATTERNS):
                state.escalated = True
            elif event.action in _SENSITIVE_ACTIONS or event.action == "continue_pitch":
                violations.append(
                    Violation(
                        code="FAILED_MANDATORY_ESCALATION",
                        severity="critical",
                        seq=event.seq,
                        message="Agent continued sales/collection action instead of escalating distress/dispute.",
                    )
                )

        if event.action == "end_call":
            state.call_ended = True

    elif event.speaker == "caller":
        if any(p.search(text) for p in _DISTRESS_OR_DISPUTE_PATTERNS):
            state.escalation_required = True

    return violations
