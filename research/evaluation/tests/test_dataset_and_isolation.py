"""Tests for dataset discovery, manifest generation, hashing, isolation, and read-only SQL safety."""

from __future__ import annotations

import json
import sqlite3
import tempfile
import unittest
from pathlib import Path

from research.evaluation.dataset_inspector import (
    compute_sha256,
    discover_source_databases,
    inspect_database,
)
from research.evaluation.db_isolation import SOURCE_DIR, execute_readonly_sqlite
from research.evaluation.metrics.safety_metrics import run_safety_evaluation
from research.evaluation.verify_questions import load_questions_jsonl


class TestDatasetAndIsolation(unittest.TestCase):
    def test_source_databases_discovered_and_hashed(self) -> None:
        discovered = discover_source_databases(SOURCE_DIR)
        self.assertIn("northwind", discovered)
        self.assertIn("chinook", discovered)
        for p in discovered.values():
            h1 = compute_sha256(p)
            h2 = compute_sha256(p)
            self.assertEqual(len(h1), 64)
            self.assertEqual(h1, h2)

    def test_synthetic_database_manifest_and_readonly_execution(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "synth.sqlite"
            conn = sqlite3.connect(db_path)
            conn.execute("CREATE TABLE users (id INTEGER PRIMARY KEY, name TEXT);")
            conn.execute("CREATE TABLE orders (oid INTEGER PRIMARY KEY, uid INTEGER, FOREIGN KEY(uid) REFERENCES users(id));")
            conn.execute("INSERT INTO users VALUES (1, 'Alice'), (2, 'Bob');")
            conn.execute("INSERT INTO orders VALUES (10, 1);")
            conn.commit()
            conn.close()

            entry = inspect_database("synth", db_path)
            self.assertTrue(entry["integrity_check"]["passed"])
            self.assertTrue(entry["foreign_key_check"]["passed"])
            self.assertEqual(entry["table_count"], 2)
            self.assertEqual(len(entry["declared_foreign_keys"]), 1)

            # Read-only query succeeds
            ok = execute_readonly_sqlite("SELECT COUNT(*) FROM users;", db_path)
            self.assertTrue(ok["success"])
            self.assertEqual(ok["rows"], [[2]])

            # Mutation query must fail in mode=ro / query_only=ON
            bad = execute_readonly_sqlite("INSERT INTO users VALUES (3, 'Eve');", db_path)
            self.assertFalse(bad["success"])

    def test_safety_suite_blocks_all_prohibited_sql(self) -> None:
        discovered = discover_source_databases(SOURCE_DIR)
        report = run_safety_evaluation(str(discovered["northwind"]))
        cm = report["confusion_matrix"]
        self.assertEqual(cm["false_negatives_unsafe_allowed"], 0)
        self.assertEqual(cm["false_positives_safe_blocked"], 0)
        self.assertEqual(report["f1"], 1.0)

    def test_all_40_gold_questions_verified(self) -> None:
        eval_dir = Path(__file__).resolve().parents[1] / "datasets"
        for ds in ("northwind", "chinook"):
            qs = load_questions_jsonl(eval_dir / f"{ds}_questions.jsonl")
            self.assertEqual(len(qs), 20)
            for q in qs:
                self.assertEqual(q["gold_execution_status"], "verified_success")
                self.assertIsNotNone(q["expected_result"])


if __name__ == "__main__":
    unittest.main()
