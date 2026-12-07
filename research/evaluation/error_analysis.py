"""
Error Analysis and Taxonomy Classification for incorrect NL-to-SQL results.

Categories:
1. Wrong table selection
2. Wrong column selection
3. Incorrect join path
4. Incorrect filter condition
5. Incorrect value interpretation
6. Incorrect aggregation
7. Incorrect GROUP BY or HAVING
8. Incorrect ORDER BY or LIMIT
9. Invalid SQL syntax
10. SQL execution failure
11. Semantically incorrect query despite successful execution
12. Other or unresolved
Plus 'unclassified' when evidence is insufficient.
Supports manual error-category overrides via a JSON mapping file.
"""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List, Optional

import sqlglot
from sqlglot import exp

ERROR_CATEGORIES = [
    "Wrong table selection",
    "Wrong column selection",
    "Incorrect join path",
    "Incorrect filter condition",
    "Incorrect value interpretation",
    "Incorrect aggregation",
    "Incorrect GROUP BY or HAVING",
    "Incorrect ORDER BY or LIMIT",
    "Invalid SQL syntax",
    "SQL execution failure",
    "Semantically incorrect query despite successful execution",
    "Other or unresolved",
    "unclassified",
]


def _extract_ast_features(sql: str) -> Dict[str, Any]:
    parsed = sqlglot.parse_one(sql, read="sqlite")
    tables = {t.name.lower() for t in parsed.find_all(exp.Table) if t.name}
    cols = {c.name.lower() for c in parsed.find_all(exp.Column) if c.name}
    joins = len(list(parsed.find_all(exp.Join)))
    has_where = parsed.find(exp.Where) is not None
    has_group = parsed.find(exp.Group) is not None
    has_having = parsed.find(exp.Having) is not None
    has_order = parsed.find(exp.Order) is not None
    has_limit = parsed.find(exp.Limit) is not None
    aggs = {type(a).__name__.lower() for a in parsed.find_all(exp.AggFunc)}
    return {
        "tables": tables,
        "cols": cols,
        "joins": joins,
        "has_where": has_where,
        "has_group": has_group,
        "has_having": has_having,
        "has_order": has_order,
        "has_limit": has_limit,
        "aggs": aggs,
    }


def classify_error(record: Dict[str, Any], manual_overrides: Optional[Dict[str, str]] = None) -> str:
    """Classifies a single failed/incorrect evaluation record conservatively."""
    key = f"{record.get('configuration')}:{record.get('question_id')}"
    if manual_overrides and key in manual_overrides:
        override = manual_overrides[key]
        if override in ERROR_CATEGORIES:
            return override

    if not record.get("final_validation_valid"):
        errs = record.get("final_validation_errors") or []
        codes = {e.get("code", "") for e in errs}
        if "UNKNOWN_TABLE_ERROR" in codes:
            return "Wrong table selection"
        if "UNKNOWN_COLUMN_ERROR" in codes:
            return "Wrong column selection"
        if "SQL_PARSE_ERROR" in codes or "EMPTY_SQL_ERROR" in codes:
            return "Invalid SQL syntax"
        return "Invalid SQL syntax"

    if not record.get("final_execution_success"):
        err_msg = (record.get("final_execution_error") or "").lower()
        if "no such table" in err_msg:
            return "Wrong table selection"
        if "no such column" in err_msg:
            return "Wrong column selection"
        return "SQL execution failure"

    # Execution succeeded, but result did not match gold
    gold_sql = record.get("gold_sql") or ""
    pred_sql = record.get("final_sql") or ""
    try:
        gf = _extract_ast_features(gold_sql)
        pf = _extract_ast_features(pred_sql)
    except Exception:
        return "Semantically incorrect query despite successful execution"

    if gf["tables"] != pf["tables"]:
        return "Wrong table selection"
    if gf["joins"] != pf["joins"]:
        return "Incorrect join path"
    if gf["aggs"] != pf["aggs"]:
        return "Incorrect aggregation"
    if gf["has_group"] != pf["has_group"] or gf["has_having"] != pf["has_having"]:
        return "Incorrect GROUP BY or HAVING"
    if gf["has_order"] != pf["has_order"] or gf["has_limit"] != pf["has_limit"]:
        return "Incorrect ORDER BY or LIMIT"
    if gf["cols"] != pf["cols"]:
        return "Wrong column selection"
    if gf["has_where"] or pf["has_where"]:
        return "Incorrect filter condition"

    return "Semantically incorrect query despite successful execution"


def analyze_errors(
    records: List[Dict[str, Any]],
    manual_overrides_path: Optional[Path] = None,
) -> Dict[str, Any]:
    overrides: Dict[str, str] = {}
    if manual_overrides_path and manual_overrides_path.exists():
        overrides = json.loads(manual_overrides_path.read_text(encoding="utf-8"))

    incorrect_records = [r for r in records if not r.get("final_execution_accurate")]
    counts: Counter[str] = Counter()
    items: List[Dict[str, Any]] = []

    for r in incorrect_records:
        cat = classify_error(r, manual_overrides=overrides)
        counts[cat] += 1
        items.append({
            "configuration": r.get("configuration"),
            "dataset": r.get("dataset"),
            "question_id": r.get("question_id"),
            "question": r.get("question"),
            "error_category": cat,
            "gold_sql": r.get("gold_sql"),
            "final_sql": r.get("final_sql"),
            "retrieved_tables": r.get("retrieved_tables"),
            "final_validation_valid": r.get("final_validation_valid"),
            "final_execution_error": r.get("final_execution_error"),
            "correction_attempts": r.get("correction_attempts"),
        })

    total_err = len(incorrect_records)
    distribution = []
    for cat in ERROR_CATEGORIES:
        c = counts.get(cat, 0)
        if c > 0:
            distribution.append({
                "category": cat,
                "count": c,
                "percentage_of_errors": round(100.0 * c / total_err, 2) if total_err > 0 else 0.0,
            })

    return {
        "total_evaluated": len(records),
        "total_incorrect": total_err,
        "distribution": distribution,
        "items": items,
    }
