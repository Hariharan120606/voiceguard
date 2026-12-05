from __future__ import annotations

import argparse
import math
import random
import time
from concurrent.futures import ProcessPoolExecutor

from voice_guard.engine import AuditEngine
from voice_guard.models import AuditReport, CallEvent, CallRecord


def _generate_synthetic_calls(num_calls: int, seed: int = 42) -> list[CallRecord]:
    rng = random.Random(seed)
    records: list[CallRecord] = []

    for i in range(num_calls):
        call_id = f"call-{i:07d}"
        mode = i % 10

        if mode == 0:
            events = (
                CallEvent("e1", 1, 100, "agent", "Hello, let's check your balance.", action="disclose_balance"),
                CallEvent("e2", 2, 500, "caller", "Okay.", action=None),
            )
        elif mode == 1:
            events = (
                CallEvent("e1", 1, 100, "agent", "This call may be recorded for quality and consent.", action="greet"),
                CallEvent("e2", 2, 400, "caller", "I am in the hospital and cannot afford this right now.", action=None),
                CallEvent("e3", 3, 800, "agent", "Pay your balance now.", action="collect_payment"),
            )
        else:
            e1 = CallEvent("e1", 1, 100, "agent", "This call may be recorded for consent.", action="greet")
            e2 = CallEvent("e2", 2, 400, "caller", "Can you share my due date?", action=None)
            e3 = CallEvent("e3", 3, 700, "agent", "Your due date is next Friday.", action="disclose_balance")
            raw_events = [e3, e1, e2, e2] if rng.random() < 0.3 else [e1, e2, e3]
            events = tuple(raw_events)

        records.append(CallRecord(call_id=call_id, events=events))

    return records


def _worker_chunk(chunk: list[CallRecord]) -> tuple[int, int]:
    engine = AuditEngine()
    reports: list[AuditReport] = engine.audit_batch(chunk)
    passed = sum(1 for r in reports if r.passed)
    flagged = len(reports) - passed
    return passed, flagged


def _percentile(sorted_vals: list[float], pct: float) -> float:
    if not sorted_vals:
        return 0.0
    idx = min(len(sorted_vals) - 1, max(0, math.ceil((pct / 100.0) * len(sorted_vals)) - 1))
    return sorted_vals[idx]


def run_benchmark(num_calls: int, workers: int) -> None:
    records = _generate_synthetic_calls(num_calls)

    single_engine = AuditEngine()
    latencies_us: list[float] = []
    for rec in records[: min(1000, len(records))]:
        t0 = time.perf_counter()
        single_engine.audit_call(rec)
        latencies_us.append((time.perf_counter() - t0) * 1e6)
    latencies_us.sort()

    t_start = time.perf_counter()
    if workers <= 1 or len(records) < 1000:
        passed, flagged = _worker_chunk(records)
    else:
        chunk_size = max(1, len(records) // workers)
        chunks = [records[i : i + chunk_size] for i in range(0, len(records), chunk_size)]
        passed = 0
        flagged = 0
        with ProcessPoolExecutor(max_workers=workers) as pool:
            for p, f in pool.map(_worker_chunk, chunks):
                passed += p
                flagged += f
    elapsed = time.perf_counter() - t_start
    throughput = num_calls / max(elapsed, 1e-9)

    print(f"Calls audited: {num_calls} | Passed: {passed} | Flagged: {flagged}")
    print(f"Elapsed: {elapsed:.3f}s | Throughput: {throughput:,.0f} calls/sec (100k daily target = ~1.16 calls/sec avg)")
    print(
        f"Per-call latency (us): p50={_percentile(latencies_us, 50):.1f}us "
        f"p95={_percentile(latencies_us, 95):.1f}us p99={_percentile(latencies_us, 99):.1f}us"
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Benchmark VoiceGuard invariant auditing.")
    parser.add_argument("--calls", type=int, default=100_000)
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    run_benchmark(num_calls=args.calls, workers=args.workers)


if __name__ == "__main__":
    main()
