import asyncio
import json
import time
import numpy as np
from typing import Dict, Any, List
from src.models import CallRecord
from src.traffic_gen import synthesize_call_stream
from src.verifier import VoiceInvariantFSM


async def audit_single_call(record: CallRecord) -> Dict[str, Any]:
    fsm = VoiceInvariantFSM()
    latencies: List[float] = []
    caught_breaches = set()

    for turn in record.turns:
        res = fsm.evaluate_turn(turn)
        latencies.append(res.latency_ms)
        caught_breaches.update(res.breaches)

    expected_breaches = set(record.injected_breaches)
    return {
        "latencies": latencies,
        "tp": len(caught_breaches & expected_breaches),
        "fp": len(caught_breaches - expected_breaches),
        "fn": len(expected_breaches - caught_breaches),
    }


async def run_fleet_audit(call_volume: int = 10000) -> Dict[str, Any]:
    calls = synthesize_call_stream(total_calls=call_volume, seed=99)
    t0 = time.perf_counter()
    results = await asyncio.gather(*(audit_single_call(c) for c in calls))
    total_sec = time.perf_counter() - t0

    all_latencies = [lat for r in results for lat in r["latencies"]]
    tp = sum(r["tp"] for r in results)
    fp = sum(r["fp"] for r in results)
    fn = sum(r["fn"] for r in results)

    throughput_per_sec = call_volume / total_sec
    projected_daily = throughput_per_sec * 86400

    return {
        "calls_audited": call_volume,
        "elapsed_seconds": round(total_sec, 4),
        "throughput_calls_per_sec": round(throughput_per_sec, 2),
        "projected_daily_capacity": int(projected_daily),
        "sla_100k_daily_met": projected_daily >= 100_000,
        "latency_p50_ms": round(float(np.percentile(all_latencies, 50)), 4),
        "latency_p95_ms": round(float(np.percentile(all_latencies, 95)), 4),
        "latency_p99_ms": round(float(np.percentile(all_latencies, 99)), 4),
        "true_positives": tp,
        "false_positives": fp,
        "false_negatives": fn,
        "precision": round(tp / (tp + fp), 4) if (tp + fp) else 1.0,
        "recall": round(tp / (tp + fn), 4) if (tp + fn) else 1.0,
    }


if __name__ == "__main__":
    summary = asyncio.run(run_fleet_audit(10000))
    print(json.dumps(summary, indent=2))
    assert summary["sla_100k_daily_met"], "Failed 100k/day SLA"
    assert summary["false_negatives"] == 0, "Missed safety violation"
    print("\n[VERIFIED] All real-time voice invariants and 100k/day throughput SLAs passed.")