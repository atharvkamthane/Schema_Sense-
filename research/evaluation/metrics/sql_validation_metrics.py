"""SQLGlot validation rate and error-code breakdown metrics."""

from __future__ import annotations

from collections import Counter
from typing import Any, Dict, List


def aggregate_validation_metrics(records: List[Dict[str, Any]]) -> Dict[str, Any]:
    n = len(records)
    if n == 0:
        return {"sample_size": 0, "initial_valid_rate": 0.0, "final_valid_rate": 0.0, "error_codes": {}}

    init_valid = sum(1 for r in records if r.get("initial_validation_valid"))
    final_valid = sum(1 for r in records if r.get("final_validation_valid"))
    codes: Counter[str] = Counter()
    for r in records:
        for err in (r.get("initial_validation_errors") or []):
            codes[err.get("code", "UNKNOWN")] += 1

    return {
        "sample_size": n,
        "initial_valid_count": init_valid,
        "final_valid_count": final_valid,
        "initial_valid_rate": round(100.0 * init_valid / n, 2),
        "final_valid_rate": round(100.0 * final_valid / n, 2),
        "initial_error_code_counts": dict(codes),
    }
