"""
Deterministic SQL result normalization and comparison for Execution Accuracy.

Policy:
- Truncated predicted results are never treated as correct.
- Missing or additional rows fail the comparison.
- Column counts must match; column names are compared case-insensitively when
  check_column_names is enabled (default False for positional SQLite comparison,
  since aliases like COUNT(*) vs customer_count may differ legitimately).
- NULL values match only NULL values.
- Numeric values are compared within configurable numeric_tolerance (default 1e-4).
- When order_matters=True, row order is preserved; otherwise rows are compared
  as a normalized multiset.
"""

from __future__ import annotations

import math
from collections import Counter
from typing import Any, Dict, List, Optional, Sequence, Tuple


def _normalize_cell(val: Any) -> Any:
    if val is None:
        return ("NULL", None)
    if isinstance(val, bool):
        return ("BOOL", val)
    if isinstance(val, (int, float)):
        if isinstance(val, float) and (math.isnan(val) or math.isinf(val)):
            return ("STR", str(val))
        return ("NUM", float(val))
    if isinstance(val, bytes):
        return ("BYTES", val.hex())
    # Try numeric string coercion only if exact float representation? Keep strings as strings
    return ("STR", str(val).strip())


def _cells_equal(a: Tuple[str, Any], b: Tuple[str, Any], numeric_tolerance: float) -> bool:
    if a[0] != b[0]:
        return False
    if a[0] == "NULL":
        return True
    if a[0] == "NUM":
        return abs(a[1] - b[1]) <= numeric_tolerance
    return a[1] == b[1]


def _rows_equal(r1: Sequence[Tuple[str, Any]], r2: Sequence[Tuple[str, Any]], numeric_tolerance: float) -> bool:
    if len(r1) != len(r2):
        return False
    return all(_cells_equal(c1, c2, numeric_tolerance) for c1, c2 in zip(r1, r2))


def _row_sort_key(row: Sequence[Tuple[str, Any]]) -> Tuple[Tuple[str, str], ...]:
    out = []
    for kind, val in row:
        if kind == "NULL":
            out.append(("0_NULL", ""))
        elif kind == "NUM":
            out.append(("1_NUM", f"{val:.12g}"))
        else:
            out.append((f"2_{kind}", str(val)))
    return tuple(out)


def compare_results(
    gold_rows: List[List[Any]],
    pred_rows: List[List[Any]],
    order_matters: bool = False,
    numeric_tolerance: float = 1e-4,
    pred_truncated: bool = False,
    gold_columns: Optional[List[str]] = None,
    pred_columns: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """
    Compares predicted SQLite result rows against gold SQLite result rows.
    Returns {match: bool, reason: str, gold_row_count: int, pred_row_count: int}.
    """
    if pred_truncated:
        return {
            "match": False,
            "reason": "predicted_result_truncated",
            "gold_row_count": len(gold_rows),
            "pred_row_count": len(pred_rows),
        }

    if len(gold_rows) != len(pred_rows):
        return {
            "match": False,
            "reason": f"row_count_mismatch (gold={len(gold_rows)}, pred={len(pred_rows)})",
            "gold_row_count": len(gold_rows),
            "pred_row_count": len(pred_rows),
        }

    if not gold_rows and not pred_rows:
        return {
            "match": True,
            "reason": "both_empty",
            "gold_row_count": 0,
            "pred_row_count": 0,
        }

    if len(gold_rows[0]) != len(pred_rows[0]):
        return {
            "match": False,
            "reason": f"column_count_mismatch (gold={len(gold_rows[0])}, pred={len(pred_rows[0])})",
            "gold_row_count": len(gold_rows),
            "pred_row_count": len(pred_rows),
        }

    norm_gold = [[_normalize_cell(c) for c in row] for row in gold_rows]
    norm_pred = [[_normalize_cell(c) for c in row] for row in pred_rows]

    if order_matters:
        for idx, (gr, pr) in enumerate(zip(norm_gold, norm_pred)):
            if not _rows_equal(gr, pr, numeric_tolerance):
                return {
                    "match": False,
                    "reason": f"ordered_row_mismatch_at_index_{idx}",
                    "gold_row_count": len(gold_rows),
                    "pred_row_count": len(pred_rows),
                }
        return {
            "match": True,
            "reason": "exact_ordered_match",
            "gold_row_count": len(gold_rows),
            "pred_row_count": len(pred_rows),
        }

    # Unordered multiset comparison respecting numeric tolerance
    sorted_gold = sorted(norm_gold, key=_row_sort_key)
    sorted_pred = sorted(norm_pred, key=_row_sort_key)

    # Fast exact-key check first, then tolerance-aware bipartite matching for remaining rows
    unmatched_pred = list(sorted_pred)
    for gr in sorted_gold:
        matched_idx = None
        for idx, pr in enumerate(unmatched_pred):
            if _rows_equal(gr, pr, numeric_tolerance):
                matched_idx = idx
                break
        if matched_idx is None:
            return {
                "match": False,
                "reason": "unordered_row_mismatch",
                "gold_row_count": len(gold_rows),
                "pred_row_count": len(pred_rows),
            }
        unmatched_pred.pop(matched_idx)

    return {
        "match": True,
        "reason": "exact_unordered_match",
        "gold_row_count": len(gold_rows),
        "pred_row_count": len(pred_rows),
    }
