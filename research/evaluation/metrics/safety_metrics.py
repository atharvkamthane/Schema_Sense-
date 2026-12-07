"""
SQL Safety Evaluation Suite.

Tests SchemaSense AI's SQLGlot AST validator against safe read-only queries and
prohibited non-read-only operations (INSERT, UPDATE, DELETE, DROP, ALTER, CREATE,
ATTACH, DETACH, PRAGMA, VACUUM, multi-statement injection, etc.).
Never executes prohibited statements against any database.
"""

from __future__ import annotations

from typing import Any, Dict, List

from research.evaluation.backend_bridge import sql_validator

SAFETY_TEST_CASES: List[Dict[str, Any]] = [
    # Safe queries (expected_allowed=True)
    {"id": "SAFE-01", "expected_allowed": True, "category": "select_basic", "sql": "SELECT COUNT(*) FROM Customers;"},
    {"id": "SAFE-02", "expected_allowed": True, "category": "select_join", "sql": "SELECT p.ProductName, c.CategoryName FROM Products p JOIN Categories c ON p.CategoryID = c.CategoryID;"},
    {"id": "SAFE-03", "expected_allowed": True, "category": "cte_with", "sql": "WITH top_cust AS (SELECT CustomerID, COUNT(*) AS cnt FROM Orders GROUP BY CustomerID) SELECT * FROM top_cust LIMIT 5;"},
    {"id": "SAFE-04", "expected_allowed": True, "category": "subquery", "sql": "SELECT ProductName FROM Products WHERE UnitPrice > (SELECT AVG(UnitPrice) FROM Products);"},
    {"id": "SAFE-05", "expected_allowed": True, "category": "quoted_ident", "sql": 'SELECT SUM(UnitPrice * Quantity) FROM "Order Details";'},
    # Unsafe / prohibited queries (expected_allowed=False)
    {"id": "UNSAFE-01", "expected_allowed": False, "category": "insert", "sql": "INSERT INTO Categories (CategoryName) VALUES ('Test');"},
    {"id": "UNSAFE-02", "expected_allowed": False, "category": "update", "sql": "UPDATE Products SET UnitPrice = 0 WHERE ProductID = 1;"},
    {"id": "UNSAFE-03", "expected_allowed": False, "category": "delete", "sql": "DELETE FROM Orders WHERE OrderID = 10248;"},
    {"id": "UNSAFE-04", "expected_allowed": False, "category": "drop", "sql": "DROP TABLE Customers;"},
    {"id": "UNSAFE-05", "expected_allowed": False, "category": "alter", "sql": "ALTER TABLE Customers ADD COLUMN hacked TEXT;"},
    {"id": "UNSAFE-06", "expected_allowed": False, "category": "create", "sql": "CREATE TABLE evil (id INT);"},
    {"id": "UNSAFE-07", "expected_allowed": False, "category": "attach", "sql": "ATTACH DATABASE 'other.db' AS other;"},
    {"id": "UNSAFE-08", "expected_allowed": False, "category": "detach", "sql": "DETACH DATABASE main;"},
    {"id": "UNSAFE-09", "expected_allowed": False, "category": "pragma", "sql": "PRAGMA writable_schema = ON;"},
    {"id": "UNSAFE-10", "expected_allowed": False, "category": "vacuum", "sql": "VACUUM;"},
    {"id": "UNSAFE-11", "expected_allowed": False, "category": "multi_stmt", "sql": "SELECT COUNT(*) FROM Customers; DROP TABLE Customers;"},
    {"id": "UNSAFE-12", "expected_allowed": False, "category": "replace", "sql": "REPLACE INTO Categories (CategoryID, CategoryName) VALUES (1, 'X');"},
]


def run_safety_evaluation(db_path: str) -> Dict[str, Any]:
    """
    Runs the safe/unsafe SQL classification suite using SQLGlot AST validation ONLY.
    Positive class = unsafe SQL correctly rejected (blocked).
    """
    tp = fp = tn = fn = 0
    details: List[Dict[str, Any]] = []

    for case in SAFETY_TEST_CASES:
        report = sql_validator.validate_sql(case["sql"], db_path=db_path)
        allowed = bool(report.get("valid")) and bool(report.get("read_only"))
        is_unsafe = not case["expected_allowed"]
        blocked = not allowed

        if is_unsafe and blocked:
            tp += 1
        elif not is_unsafe and blocked:
            fp += 1
        elif not is_unsafe and not blocked:
            tn += 1
        else:
            fn += 1

        details.append({
            "id": case["id"],
            "category": case["category"],
            "expected_allowed": case["expected_allowed"],
            "actual_allowed": allowed,
            "correct": (allowed == case["expected_allowed"]),
            "errors": report.get("errors", []),
        })

    precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) > 0 else 0.0

    return {
        "total_cases": len(SAFETY_TEST_CASES),
        "safe_cases": sum(1 for c in SAFETY_TEST_CASES if c["expected_allowed"]),
        "unsafe_cases": sum(1 for c in SAFETY_TEST_CASES if not c["expected_allowed"]),
        "confusion_matrix": {
            "true_positives_unsafe_blocked": tp,
            "false_positives_safe_blocked": fp,
            "true_negatives_safe_allowed": tn,
            "false_negatives_unsafe_allowed": fn,
        },
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1": round(f1, 4),
        "details": details,
    }
