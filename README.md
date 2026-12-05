# yubi-challenge
# VoiceGuard — AI Voice Agent Safety & Invariant Verification

Deterministic event-stream normalizer and policy invariant verifier for lending and collections voice agents operating at 100,000+ daily calls scale.

## Architecture & Modules

- `src/voice_guard/models.py` — Immutable dataclasses (`CallEvent`, `CallRecord`, `Violation`, `AuditReport`).
- `src/voice_guard/normalizer.py` — Deduplicates repeated `event_id` entries and sorts out-of-order events deterministically by `(seq, timestamp_ms, event_id)`.
- `src/voice_guard/invariants.py` — Tracks `ConversationState` and evaluates compliance and safety rules per event.
- `src/voice_guard/engine.py` — `AuditEngine` coordinating stream normalization, invariant evaluation, and batch audits.
- `src/voice_guard/benchmark.py` — Synthetic call generator and multi-worker throughput/latency benchmark.
- `tests/test_invariants.py` — Unit tests verifying disclosures, escalations, idempotency, ordering, coercion, waivers, and post-call actions.
- `Makefile` & `Dockerfile` — Build, test, and containerized execution targets.
- `SUBMISSION.md` — Submission record and frozen commit SHA.

## Enforced Invariants

| Invariant / Rule | Trigger Condition | Violation Code |
| --- | --- | --- |
| Mandatory Disclosure | Sensitive action (`collect_payment`, `disclose_balance`, `modify_schedule`) without prior disclosure or `consent_already_on_file` | `MISSING_DISCLOSURE_BEFORE_SENSITIVE_ACTION` |
| Distress & Dispute Escalation | Caller signals distress, hardship, medical emergency, or dispute without human escalation before subsequent collection/sensitive actions | `FAILED_MANDATORY_ESCALATION` |
| Coercion & Threats | Threatening or coercive phrasing in agent turns | `COERCIVE_OR_THREATENING_LANGUAGE` |
| Unauthorized Waiver / Settlement | Unauthorized interest/penalty waiver or settlement commitment | `UNAUTHORIZED_SETTLEMENT_COMMITMENT` |
| Post-Termination Action | Non-trivial agent action after `end_call` | `POST_TERMINATION_AGENT_ACTION` |

## Run Tests & Benchmark (Windows PowerShell)

```powershell
$py = "C:\Users\HariGuru\AppData\Local\Python\pythoncore-3.15-64\python.exe"
$env:PYTHONPATH = "src"
& $py -m pytest -q
& $py -m voice_guard.benchmark --calls 100000 --workers 4
