"""Tests for result comparison, retrieval/latency metrics, checkpoint/resume, and report/chart generation."""

from __future__ import annotations

import json
import shutil
import unittest
from pathlib import Path

from research.evaluation.analyze_results import analyze_run
from research.evaluation.generate_reports import generate_charts, generate_markdown_reports
from research.evaluation.metrics.latency_metrics import aggregate_latency_metrics
from research.evaluation.metrics.result_comparison import compare_results
from research.evaluation.metrics.retrieval_metrics import compute_question_retrieval_metrics
from research.evaluation.run_evaluation import RESULTS_RAW_DIR, run_evaluation
from research.evaluation.db_isolation import WORKING_DIR


class TestMetricsAndReporting(unittest.TestCase):
    def test_result_comparison_normalization_tolerance_and_ordering(self) -> None:
        # Numeric tolerance + unordered
        res1 = compare_results([[1, 10.00001], [2, None]], [[2, None], [1, 10.0]], order_matters=False, numeric_tolerance=1e-4)
        self.assertTrue(res1["match"])

        # Ordered mismatch
        res2 = compare_results([[1, "a"], [2, "b"]], [[2, "b"], [1, "a"]], order_matters=True)
        self.assertFalse(res2["match"])

        # Truncation never passes
        res3 = compare_results([[1]], [[1]], pred_truncated=True)
        self.assertFalse(res3["match"])
        self.assertEqual(res3["reason"], "predicted_result_truncated")

    def test_retrieval_and_latency_metrics(self) -> None:
        na = compute_question_retrieval_metrics([], None, ["Customers"], ["Customers.CustomerID"], retrieval_applicable=False)
        self.assertFalse(na["applicable"])
        self.assertIsNone(na["precision_at_k"])

        m = compute_question_retrieval_metrics(
            retrieved_items=[
                {"type": "table", "table": "Customers", "column": None, "score": 0.9},
                {"type": "column", "table": "Customers", "column": "CustomerID", "score": 0.8},
            ],
            retrieved_tables=["Customers"],
            expected_tables=["Customers"],
            expected_columns=["Customers.CustomerID"],
            retrieval_applicable=True,
        )
        self.assertEqual(m["table_precision"], 1.0)
        self.assertEqual(m["table_recall"], 1.0)
        self.assertEqual(m["column_f1"], 1.0)

        lat = aggregate_latency_metrics([
            {"timings": {"total_latency_ms": 100.0}},
            {"timings": {"total_latency_ms": 200.0}},
            {"timings": {"total_latency_ms": 300.0}},
        ])
        self.assertEqual(lat["total_latency_ms"]["mean_ms"], 200.0)
        self.assertEqual(lat["total_latency_ms"]["median_ms"], 200.0)

    def test_offline_checkpoint_resume_and_report_generation(self) -> None:
        test_run_id = "_unit_test_synth_run"
        try:
            # Run 1 question offline (use_llm=False) on Config A
            m1 = run_evaluation(
                dataset="northwind",
                configuration="A",
                limit=1,
                max_retries=0,
                run_id=test_run_id,
                use_llm=False,
            )
            self.assertEqual(m1["completed_questions"], 1)
            self.assertTrue(m1["source_hashes_unchanged"])

            # Resume should not duplicate the already-completed record
            m2 = run_evaluation(
                dataset="northwind",
                configuration="A",
                limit=1,
                max_retries=0,
                resume=True,
                run_id=test_run_id,
                use_llm=False,
            )
            self.assertEqual(m2["completed_questions"], 1)

            summary = analyze_run(test_run_id)
            charts = generate_charts(summary, test_run_id)
            reports = generate_markdown_reports(summary, test_run_id, charts)
            self.assertTrue(len(charts) >= 6)
            self.assertEqual(len(reports), 2)
            for p in charts + reports:
                self.assertTrue(Path(p).exists())
        finally:
            # Clean up synthetic unit-test artifacts so they never mix with benchmark results
            eval_res = RESULTS_RAW_DIR.parent
            for p in [
                RESULTS_RAW_DIR / f"{test_run_id}.jsonl",
                RESULTS_RAW_DIR / f"{test_run_id}_manifest.json",
                eval_res / "processed" / f"{test_run_id}_summary.json",
            ]:
                if p.exists():
                    p.unlink()
            for d in [
                eval_res / "tables" / test_run_id,
                eval_res / "charts" / test_run_id,
                WORKING_DIR / test_run_id,
            ]:
                if d.exists():
                    shutil.rmtree(d, ignore_errors=True)
            for r in (eval_res / "reports").glob(f"{test_run_id}_*"):
                r.unlink(missing_ok=True)


if __name__ == "__main__":
    unittest.main()
