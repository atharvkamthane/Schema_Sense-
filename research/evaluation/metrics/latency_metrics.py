"""Latency aggregation metrics (mean, median, p95) per processing stage."""

from __future__ import annotations

from typing import Any, Dict, List
import numpy as np

LATENCY_STAGES = [
    "retrieval_time_ms",
    "context_construction_time_ms",
    "llm_generation_time_ms",
    "sql_validation_time_ms",
    "self_correction_time_ms",
    "sqlite_execution_time_ms",
    "total_latency_ms",
]


def _summary_stats(values: List[float]) -> Dict[str, float]:
    if not values:
        return {"mean_ms": 0.0, "median_ms": 0.0, "p95_ms": 0.0}
    arr = np.array(values, dtype=float)
    return {
        "mean_ms": round(float(np.mean(arr)), 2),
        "median_ms": round(float(np.median(arr)), 2),
        "p95_ms": round(float(np.percentile(arr, 95)), 2),
    }


def aggregate_latency_metrics(records: List[Dict[str, Any]]) -> Dict[str, Dict[str, float]]:
    """Computes mean, median, and 95th percentile latency for every stage."""
    out: Dict[str, Dict[str, float]] = {}
    for stage in LATENCY_STAGES:
        vals = [
            float((r.get("timings") or {}).get(stage, 0.0))
            for r in records
        ]
        out[stage] = _summary_stats(vals)
    return out
