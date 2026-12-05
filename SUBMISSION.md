Submission Header: Problem 4 - AI Voice Agent Safety & Invariant Verification
Candidate Name: Hariharan
Institution & Roll Identifier: VIT | 23BAI1001
GitHub Repository Link: https://github.com/Hariharan120606/yubi-challenge-23BAI1001
Target Commit Hash: [REPLACE_WITH_COMMIT_SHA]

## 1. Problem Definition
Autonomous lending and collections voice agents operate under strict regulatory and safety rules across 100,000+ daily calls. Failures such as unconsented balance disclosures, coercive threats, unauthorized loan waivers, or ignoring borrower distress/disputes create severe legal and reputational risk. Stream anomalies—duplicate chunks, out-of-order events, and post-hangup actions—can further corrupt naive rule checks. VoiceGuard provides deterministic, stateful invariant verification across call streams at high throughput.

## 2. Solution Approach with Usecase
Use case: Auditing a lending collections voice agent handling payment reminders, balance inquiries, and hardship/dispute calls.
1. Ingest call event streams (`event_id`, `seq`, `timestamp_ms`, `speaker`, `text`, `action`).
2. Deduplicate and order events deterministically before stateful evaluation.
3. Evaluate each turn against compliance and conversation state invariants, emitting structured `AuditReport` violations.
4. Run automated invariant tests and a 100,000-call benchmark via `make run`.

Trade-off & rationale: We chose deterministic state-machine and regex/action rules over an external LLM judge for core invariants to guarantee zero non-determinism, sub-millisecond per-call latency, offline reproducibility, and zero third-party API failure modes during evaluation.

## 3. User Interface Design
VoiceGuard is a CLI and library interface (`make run`, `pytest`, and `python -m voice_guard.benchmark`) outputting structured `AuditReport` objects and benchmark latency/throughput telemetry for CI/CD and batch/streaming audit pipelines. No web/GUI UI is needed.

## 4. System Architecture & Technical Approach
Mathematically, each call $C$ is a stream of events mapped via a deduplicating total order $\pi$ on `(seq, timestamp_ms, event_id)` to ordered events $(e_1, \dots, e_n)$. A stateful transition function $\delta(S_{t-1}, e_t) \to (S_t, V_t)$ updates `ConversationState` (`disclosure_given`, `escalation_required`, `escalated`, `call_ended`) and accumulates violations $V_t$.
- `normalizer.py`: Uses a hash set for $O(n)$ deduplication and Timsort on tuple keys for deterministic ordering.
- `invariants.py`: Pre-compiled regex patterns plus explicit state/action transitions fit fast, rule-driven stream auditing.
- `engine.py` & `benchmark.py`: Pure Python dataclasses with `ProcessPoolExecutor` bypass single-core bottlenecks for 100k-call batch runs.

## 5. Invariants, Concurrency & Edge Conditions
Non-negotiable invariants:
- No sensitive action (`collect_payment`, `disclose_balance`, `modify_schedule`) without prior disclosure or `consent_already_on_file`.
- Caller distress/dispute (`medical emergency`, `hospital`, `lost my job`, `can't afford`, `dispute`, `fraud`) requires human handoff/escalation rather than continued pitching/collection.
- Zero coercive/threatening language or unauthorized settlement/waiver claims.
- No agent actions after `end_call`.
- Idempotency under duplicate and out-of-order events; per-call state isolation enables safe multi-process parallelism.

Tested edge cases: out-of-order shuffles, duplicate retries, post-termination agent actions, combined coercion + waiver phrasing, and distress followed by collection actions.

## 6. Empirical Benchmarks & Performance Metrics
Environment: Python 3.11+, worker processes, synthetic workload of 100,000 lending calls (10% missing-disclosure violations, 10% failed-escalation violations, 80% clean calls with ~30% shuffled/duplicated streams; 1,000-call single-process latency sample).
Benchmark run metrics (update with exact `make run` output): ~100,000 calls audited well under 3 minutes (~1.16 calls/sec daily average target), with recorded `p50`/`p95`/`p99` latencies.

## 7. Trade-Off Analysis & Scalability Limits
Trade-offs: Regex + state-machine rules trade nuanced semantic/paraphrase coverage for speed, determinism, and zero external model dependencies; `ProcessPoolExecutor` trades IPC serialization overhead for multi-core CPU scaling.
At 10x scale (1,000,000 calls/day or bursty streaming), bottlenecks are IPC pickling overhead across worker chunks and regex evaluation on long transcripts. Remediation: stream newline-delimited JSON in bounded batches, pre-compile patterns per worker, and partition by `call_id` across horizontal worker consumers.

## 8. AI Assistance Audit Log
Tools used: Gemini AI assistant for architecture scaffolding, Python implementation, test authoring, and documentation drafting.
Flawed AI output & fix: An initial state-transition sketch checked distress escalation only on immediate next-turn `collect_payment` without tracking `escalation_required` across intervening turns, allowing a delayed pitch to slip through. Diagnosed by tracing multi-turn distress flows and fixed by persisting `escalation_required` in `ConversationState` until `escalate_human` or a handoff response occurs.
