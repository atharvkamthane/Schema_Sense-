"""
Execution Accuracy, Exact Match, Validation Rate, Execution Success Rate,
and Self-Correction performance metrics.
"""

from __future__ import annotations

import re
from typing import Any, Dict, List

import sqlglot


def normalize_sql_for_exact_match(sql: str) -> str:
    """Normalizes SQLite SQL using SQLGlot AST canonicalization with whitespace fallback."""
    clean = (sql or "").strip().rstrip(";").strip()
    if not clean:
        return ""
    try:
        parsed = sqlglot.parse_one(clean, read="sqlite")
        return parsed.sql(dialect="sqlite", normalize=True).strip().lower()
    except Exception:
        return re.sub(r"\s+", " ", clean).strip().lower()


def is_exact_match(gold_sql: str, pred_sql: str) -> bool:
    g = normalize_sql_for_exact_match(gold_sql)
    p = normalize_sql_for_exact_match(pred_sql)
    return bool(g) and g == p


def compute_execution_and_correction_metrics(records: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Aggregates Execution Accuracy, Exact Match, Validation Rate, Execution Success Rate,
    and Self-Correction metrics across a list of per-question evaluation records.
    """
    n = len(records)
    if n == 0:
        return {
            "sample_size": 0,
            "initial_execution_accuracy": 0.0,
            "final_execution_accuracy": 0.0,
            "exact_match_rate": 0.0,
            "initial_validation_rate": 0.0,
            "final_validation_rate": 0.0,
            "initial_execution_success_rate": 0.0,
            "final_execution_success_rate": 0.0,
            "correction_attempts_total": 0,
            "correction_triggered_count": 0,
            "successful_corrections": 0,
            "failed_corrections": 0,
        }

    init_exec_acc = sum(1 for r in records if r.get("initial_execution_accurate"))
    final_exec_acc = sum(1 for r in records if r.get("final_execution_accurate"))
    exact_matches = sum(1 for r in records if r.get("exact_match"))
    init_valid = sum(1 for r in records if r.get("initial_validation_valid"))
    final_valid = sum(1 for r in records if r.get("final_validation_valid"))
    init_exec_ok = sum(1 for r in records if r.get("initial_execution_success"))
    final_exec_ok = sum(1 for r in records if r.get("final_execution_success"))

    attempts_total = sum(int(r.get("correction_attempts", 0)) for r in records)
    triggered = sum(1 for r in records if int(r.get("correction_attempts", 0)) > 0)
    # A correction is successful if initial failed accuracy (or failed execution/validation) and final succeeded
    successful_corr = sum(
        1
        for r in records
        if int(r.get("correction_attempts", 0)) > 0
        and not r.get("initial_execution_accurate")
        and r.get("final_execution_accurate")
    )
    failed_corr = triggered - successful_corr

    return {
        "sample_size": n,
        "initial_correct_count": init_exec_acc,
        "final_correct_count": final_exec_acc,
        "initial_execution_accuracy": round(100.0 * init_exec_acc / n, 2),
        "final_execution_accuracy": round(100.0 * final_exec_acc / n, 2),
        "exact_match_count": exact_matches,
        "exact_match_rate": round(100.0 * exact_matches / n, 2),
        "initial_validation_rate": round(100.0 * init_valid / n, 2),
        "final_validation_rate": round(100.0 * final_valid / n, 2),
        "initial_execution_success_rate": round(100.0 * init_exec_ok / n, 2),
        "final_execution_success_rate": round(100.0 * final_exec_ok / n, 2),
        "correction_attempts_total": attempts_total,
        "correction_triggered_count": triggered,
        "successful_corrections": successful_corr,
        "failed_corrections": failed_corr,
    }
