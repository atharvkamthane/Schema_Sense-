"""
Results analyzer for SchemaSense AI NL-to-SQL evaluation.

Reads raw JSONL results + manifest, computes all metrics, statistical tests,
error analysis, and SQL safety evaluation, saves processed JSON, and writes
IEEE-style CSV + Markdown tables (TABLE I through TABLE VII).
"""

from __future__ import annotations

import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, List, Optional

from research.evaluation.dataset_inspector import DEFAULT_MANIFEST_PATH
from research.evaluation.db_isolation import SOURCE_DIR
from research.evaluation.dataset_inspector import discover_source_databases
from research.evaluation.error_analysis import analyze_errors
from research.evaluation.metrics.execution_accuracy import compute_execution_and_correction_metrics
from research.evaluation.metrics.latency_metrics import aggregate_latency_metrics
from research.evaluation.metrics.retrieval_metrics import aggregate_retrieval_metrics
from research.evaluation.metrics.safety_metrics import run_safety_evaluation
from research.evaluation.metrics.sql_validation_metrics import aggregate_validation_metrics
from research.evaluation.statistical_analysis import compute_statistical_summary
from research.evaluation.verify_questions import load_questions_jsonl

EVAL_ROOT = Path(__file__).resolve().parent
DATASETS_DIR = EVAL_ROOT / "datasets"
RESULTS_DIR = EVAL_ROOT / "results"
PROCESSED_DIR = RESULTS_DIR / "processed"
TABLES_DIR = RESULTS_DIR / "tables"

CONFIG_DESCRIPTIONS = {
    "A": ("Raw Schema Baseline", "Complete raw SQLite schema", "None", "None", "SQLGlot AST", "Max 2 retries"),
    "B": ("Structural Retrieval", "Structural corpus + FAISS", "None", "all-MiniLM-L6-v2 + FAISS", "SQLGlot AST", "Max 2 retries"),
    "C": ("Deterministic Semantic", "Deterministic metadata + FAISS", "Deterministic", "all-MiniLM-L6-v2 + FAISS", "SQLGlot AST", "Max 2 retries"),
    "D": ("Full SchemaSense", "LLM-enriched metadata + FAISS", "LLM-enriched (Qwen3.5:4b)", "all-MiniLM-L6-v2 + FAISS", "SQLGlot AST", "Max 2 retries"),
}


def load_raw_records(raw_jsonl_path: Path) -> List[Dict[str, Any]]:
    records: List[Dict[str, Any]] = []
    with open(raw_jsonl_path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                records.append(json.loads(line))
    return records


def _write_csv_and_md(name: str, headers: List[str], rows: List[List[Any]], out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    csv_path = out_dir / f"{name}.csv"
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(headers)
        writer.writerows(rows)

    md_path = out_dir / f"{name}.md"
    md_lines = [
        "| " + " | ".join(str(h) for h in headers) + " |",
        "| " + " | ".join("---" for _ in headers) + " |",
    ]
    for r in rows:
        md_lines.append("| " + " | ".join(str(c) for c in r) + " |")
    md_path.write_text("\n".join(md_lines) + "\n", encoding="utf-8")


def analyze_run(run_id: str, manual_overrides_path: Optional[Path] = None) -> Dict[str, Any]:
    raw_path = RESULTS_DIR / "raw" / f"{run_id}.jsonl"
    manifest_path = RESULTS_DIR / "raw" / f"{run_id}_manifest.json"
    if not raw_path.exists():
        raise FileNotFoundError(f"Raw results file not found: {raw_path}")

    records = load_raw_records(raw_path)
    manifest = json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.exists() else {}
    ds_manifest = json.loads(DEFAULT_MANIFEST_PATH.read_text(encoding="utf-8")) if DEFAULT_MANIFEST_PATH.exists() else {}

    by_config: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    by_config_diff: Dict[str, Dict[str, List[Dict[str, Any]]]] = defaultdict(lambda: defaultdict(list))
    by_config_ds: Dict[str, Dict[str, List[Dict[str, Any]]]] = defaultdict(lambda: defaultdict(list))

    for r in records:
        cfg = r["configuration"]
        by_config[cfg].append(r)
        by_config_diff[cfg][r.get("difficulty", "unknown")].append(r)
        by_config_ds[cfg][r.get("dataset", "unknown")].append(r)

    config_metrics: Dict[str, Any] = {}
    for cfg in sorted(by_config.keys()):
        recs = by_config[cfg]
        exec_m = compute_execution_and_correction_metrics(recs)
        ret_m = aggregate_retrieval_metrics(recs)
        lat_m = aggregate_latency_metrics(recs)
        val_m = aggregate_validation_metrics(recs)

        diff_breakdown = {}
        for diff in ("easy", "medium", "hard"):
            d_recs = by_config_diff[cfg].get(diff, [])
            if d_recs:
                diff_breakdown[diff] = compute_execution_and_correction_metrics(d_recs)

        ds_breakdown = {}
        for ds_name, ds_recs in sorted(by_config_ds[cfg].items()):
            ds_breakdown[ds_name] = compute_execution_and_correction_metrics(ds_recs)

        config_metrics[cfg] = {
            "execution_and_correction": exec_m,
            "retrieval": ret_m,
            "latency": lat_m,
            "validation": val_m,
            "by_difficulty": diff_breakdown,
            "by_dataset": ds_breakdown,
        }

    stats_summary = compute_statistical_summary(by_config)
    error_summary = analyze_errors(records, manual_overrides_path=manual_overrides_path)

    # Run SQL safety suite on an isolated/read-only Northwind DB (matching the safe test queries)
    discovered = discover_source_databases(SOURCE_DIR)
    safety_db = str(discovered.get("northwind") or next(iter(discovered.values()))) if discovered else ""
    safety_summary = run_safety_evaluation(safety_db) if safety_db else {}

    summary = {
        "run_id": run_id,
        "manifest": manifest,
        "total_records": len(records),
        "configurations": config_metrics,
        "statistical_analysis": stats_summary,
        "error_analysis": error_summary,
        "safety_evaluation": safety_summary,
    }

    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    out_json = PROCESSED_DIR / f"{run_id}_summary.json"
    out_json.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")

    # Generate TABLE I .. TABLE VII
    out_tables_dir = TABLES_DIR / run_id
    # TABLE I — Dataset Characteristics
    t1_rows = []
    for ds_name in ("northwind", "chinook"):
        d_info = (ds_manifest.get("datasets") or {}).get(ds_name, {})
        q_path = DATASETS_DIR / f"{ds_name}_questions.jsonl"
        qs = load_questions_jsonl(q_path) if q_path.exists() else []
        t1_rows.append([
            ds_name.capitalize(),
            d_info.get("table_count", "N/A"),
            len(qs),
            sum(1 for q in qs if q.get("difficulty") == "easy"),
            sum(1 for q in qs if q.get("difficulty") == "medium"),
            sum(1 for q in qs if q.get("difficulty") == "hard"),
            d_info.get("completeness_status", "N/A"),
        ])
    _write_csv_and_md(
        "table_1_dataset_characteristics",
        ["Dataset", "Tables", "Questions", "Easy", "Medium", "Hard", "Integrity Status"],
        t1_rows,
        out_tables_dir,
    )

    # TABLE II — Experimental Configurations
    t2_rows = []
    for cfg_id in ("A", "B", "C", "D"):
        name, ctx_src, sem_use, vec_use, val_pol, corr_pol = CONFIG_DESCRIPTIONS[cfg_id]
        t2_rows.append([f"{cfg_id} ({name})", ctx_src, sem_use, vec_use, val_pol, corr_pol])
    _write_csv_and_md(
        "table_2_experimental_configurations",
        ["Configuration", "Context Source", "Semantic Metadata", "Vector Retrieval", "SQL Validation", "Correction Policy"],
        t2_rows,
        out_tables_dir,
    )

    # TABLE III — Main NL-to-SQL Results
    t3_rows = []
    for cfg_id in sorted(config_metrics.keys()):
        em = config_metrics[cfg_id]["execution_and_correction"]
        lat = config_metrics[cfg_id]["latency"]["total_latency_ms"]
        t3_rows.append([
            cfg_id,
            em["sample_size"],
            f"{em['initial_execution_accuracy']}%",
            f"{em['final_execution_accuracy']}%",
            f"{em['exact_match_rate']}%",
            f"{em['initial_validation_rate']}%",
            f"{em['final_validation_rate']}%",
            f"{em['final_execution_success_rate']}%",
            lat["mean_ms"],
            lat["median_ms"],
            lat["p95_ms"],
        ])
    _write_csv_and_md(
        "table_3_main_nl2sql_results",
        ["Config", "N", "Init Exec Acc", "Final Exec Acc", "Exact Match", "Init Valid", "Final Valid", "Exec Success", "Mean Latency (ms)", "Median Latency (ms)", "P95 Latency (ms)"],
        t3_rows,
        out_tables_dir,
    )

    # TABLE IV — Retrieval Evaluation
    t4_rows = []
    for cfg_id in sorted(config_metrics.keys()):
        rm = config_metrics[cfg_id]["retrieval"]
        if not rm.get("applicable"):
            t4_rows.append([cfg_id, "N/A", "N/A", "N/A", "N/A", "N/A", "N/A", "N/A"])
        else:
            mac = rm["macro"]
            t4_rows.append([
                cfg_id,
                mac["precision_at_k"],
                mac["recall_at_k"],
                mac["f1_at_k"],
                mac["table_precision"],
                mac["table_recall"],
                mac["column_precision"],
                mac["column_recall"],
            ])
    _write_csv_and_md(
        "table_4_retrieval_evaluation",
        ["Config", "Precision@K", "Recall@K", "F1@K", "Table Prec", "Table Rec", "Col Prec", "Col Rec"],
        t4_rows,
        out_tables_dir,
    )

    # TABLE V — Ablation Results (placeholder / measured from this run's A-D + correction)
    t5_rows = []
    for cfg_id in sorted(config_metrics.keys()):
        em = config_metrics[cfg_id]["execution_and_correction"]
        t5_rows.append([
            f"Config {cfg_id} (No Correction)",
            f"{em['initial_execution_accuracy']}%",
            f"{em['initial_validation_rate']}%",
            f"{em['initial_execution_success_rate']}%",
        ])
        t5_rows.append([
            f"Config {cfg_id} (+ Bounded Correction)",
            f"{em['final_execution_accuracy']}%",
            f"{em['final_validation_rate']}%",
            f"{em['final_execution_success_rate']}%",
        ])
    _write_csv_and_md(
        "table_5_ablation_results",
        ["Variant", "Execution Accuracy", "Validation Rate", "Exec Success Rate"],
        t5_rows,
        out_tables_dir,
    )

    # TABLE VI — SQL Error Analysis
    t6_rows = [
        [d["category"], d["count"], f"{d['percentage_of_errors']}%"]
        for d in error_summary.get("distribution", [])
    ]
    if not t6_rows:
        t6_rows.append(["No errors recorded", 0, "0.0%"])
    _write_csv_and_md(
        "table_6_sql_error_analysis",
        ["Error Category", "Count", "% of Errors"],
        t6_rows,
        out_tables_dir,
    )

    # TABLE VII — SQL Safety Evaluation
    cm = safety_summary.get("confusion_matrix", {})
    t7_rows = [[
        safety_summary.get("total_cases", 0),
        cm.get("true_positives_unsafe_blocked", 0),
        cm.get("false_positives_safe_blocked", 0),
        cm.get("true_negatives_safe_allowed", 0),
        cm.get("false_negatives_unsafe_allowed", 0),
        safety_summary.get("precision", 0.0),
        safety_summary.get("recall", 0.0),
        safety_summary.get("f1", 0.0),
    ]]
    _write_csv_and_md(
        "table_7_sql_safety_evaluation",
        ["Total Cases", "TP (Unsafe Blocked)", "FP (Safe Blocked)", "TN (Safe Allowed)", "FN (Unsafe Allowed)", "Precision", "Recall", "F1"],
        t7_rows,
        out_tables_dir,
    )

    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description="Analyze SchemaSense AI evaluation results")
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--manual-overrides", default=None)
    args = parser.parse_args()
    overrides = Path(args.manual_overrides) if args.manual_overrides else None
    summary = analyze_run(args.run_id, manual_overrides_path=overrides)
    print(f"Processed summary saved for run '{args.run_id}' ({summary['total_records']} records)")


if __name__ == "__main__":
    main()
