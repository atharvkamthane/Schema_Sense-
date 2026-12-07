"""
Schema Retrieval Metrics (Precision@K, Recall@K, F1, Table & Column Precision/Recall).

Configuration A does not use retrieval and is marked N/A (retrieval_applicable=False)
rather than 0.
"""

from __future__ import annotations

from typing import Any, Dict, Iterable, List, Optional, Set


def _prf(tp: int, pred_count: int, gold_count: int) -> Dict[str, float]:
    precision = (tp / pred_count) if pred_count > 0 else 0.0
    recall = (tp / gold_count) if gold_count > 0 else 0.0
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) > 0 else 0.0
    return {
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1": round(f1, 4),
        "tp": tp,
        "predicted_count": pred_count,
        "expected_count": gold_count,
    }


def compute_question_retrieval_metrics(
    retrieved_items: Optional[List[Dict[str, Any]]],
    retrieved_tables: Optional[List[str]],
    expected_tables: Iterable[str],
    expected_columns: Iterable[str],
    retrieval_applicable: bool = True,
) -> Dict[str, Any]:
    """
    Computes table-level, column-level, and combined Precision@K / Recall@K / F1
    for a single question.
    """
    if not retrieval_applicable:
        return {
            "applicable": False,
            "table_precision": None,
            "table_recall": None,
            "table_f1": None,
            "column_precision": None,
            "column_recall": None,
            "column_f1": None,
            "precision_at_k": None,
            "recall_at_k": None,
            "f1_at_k": None,
        }

    exp_tables_norm = {t.lower() for t in expected_tables}
    exp_cols_norm = {c.lower() for c in expected_columns}

    # Tables in context (direct + 1-hop expanded) vs direct retrieved items
    pred_tables_norm: Set[str] = {t.lower() for t in (retrieved_tables or [])}
    pred_cols_norm: Set[str] = set()
    for item in (retrieved_items or []):
        t = (item.get("table") or "").lower()
        c = (item.get("column") or "").lower()
        if t:
            pred_tables_norm.add(t)
        if t and c:
            pred_cols_norm.add(f"{t}.{c}")

    t_tp = len(pred_tables_norm & exp_tables_norm)
    c_tp = len(pred_cols_norm & exp_cols_norm)

    t_metrics = _prf(t_tp, len(pred_tables_norm), len(exp_tables_norm))
    c_metrics = _prf(c_tp, len(pred_cols_norm), len(exp_cols_norm))

    # Combined entity-level @K across retrieved_items (each item is a table or table.column)
    exp_entities = {f"table:{t}" for t in exp_tables_norm} | {f"col:{c}" for c in exp_cols_norm}
    pred_entities: Set[str] = set()
    for item in (retrieved_items or []):
        t = (item.get("table") or "").lower()
        c = (item.get("column") or "").lower()
        if item.get("type") == "table" and t:
            pred_entities.add(f"table:{t}")
        elif item.get("type") == "column" and t and c:
            pred_entities.add(f"col:{t}.{c}")
            pred_entities.add(f"table:{t}")
    e_tp = len(pred_entities & exp_entities)
    e_metrics = _prf(e_tp, len(pred_entities), len(exp_entities))

    return {
        "applicable": True,
        "table_precision": t_metrics["precision"],
        "table_recall": t_metrics["recall"],
        "table_f1": t_metrics["f1"],
        "table_tp": t_tp,
        "table_pred_count": len(pred_tables_norm),
        "table_exp_count": len(exp_tables_norm),
        "column_precision": c_metrics["precision"],
        "column_recall": c_metrics["recall"],
        "column_f1": c_metrics["f1"],
        "column_tp": c_tp,
        "column_pred_count": len(pred_cols_norm),
        "column_exp_count": len(exp_cols_norm),
        "precision_at_k": e_metrics["precision"],
        "recall_at_k": e_metrics["recall"],
        "f1_at_k": e_metrics["f1"],
    }


def aggregate_retrieval_metrics(records: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Computes macro and micro averages over retrieval metrics for applicable records."""
    applicable = [r.get("retrieval_metrics") for r in records if (r.get("retrieval_metrics") or {}).get("applicable")]
    if not applicable:
        return {"applicable": False, "sample_size": 0}

    n = len(applicable)
    macro = {
        "precision_at_k": round(sum(m["precision_at_k"] for m in applicable) / n, 4),
        "recall_at_k": round(sum(m["recall_at_k"] for m in applicable) / n, 4),
        "f1_at_k": round(sum(m["f1_at_k"] for m in applicable) / n, 4),
        "table_precision": round(sum(m["table_precision"] for m in applicable) / n, 4),
        "table_recall": round(sum(m["table_recall"] for m in applicable) / n, 4),
        "table_f1": round(sum(m["table_f1"] for m in applicable) / n, 4),
        "column_precision": round(sum(m["column_precision"] for m in applicable) / n, 4),
        "column_recall": round(sum(m["column_recall"] for m in applicable) / n, 4),
        "column_f1": round(sum(m["column_f1"] for m in applicable) / n, 4),
    }

    t_tp = sum(m["table_tp"] for m in applicable)
    t_pred = sum(m["table_pred_count"] for m in applicable)
    t_exp = sum(m["table_exp_count"] for m in applicable)
    c_tp = sum(m["column_tp"] for m in applicable)
    c_pred = sum(m["column_pred_count"] for m in applicable)
    c_exp = sum(m["column_exp_count"] for m in applicable)

    t_micro = _prf(t_tp, t_pred, t_exp)
    c_micro = _prf(c_tp, c_pred, c_exp)

    return {
        "applicable": True,
        "sample_size": n,
        "macro": macro,
        "micro": {
            "table_precision": t_micro["precision"],
            "table_recall": t_micro["recall"],
            "table_f1": t_micro["f1"],
            "column_precision": c_micro["precision"],
            "column_recall": c_micro["recall"],
            "column_f1": c_micro["f1"],
        },
    }
