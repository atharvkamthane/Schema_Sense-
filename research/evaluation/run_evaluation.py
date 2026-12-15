"""
Reproducible sequential CLI evaluation runner for SchemaSense AI NL-to-SQL.

Supports:
  python -m research.evaluation.run_evaluation --dataset northwind|chinook|all
    --configuration A|B|C|D|all --limit N --max-retries 2 --resume --pilot
    --disable-correction --run-id <id>
"""

from __future__ import annotations

import argparse
import json
import os
import platform
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import sqlglot

from research.evaluation.adapters import get_adapter
from research.evaluation.backend_bridge import (
    call_qwen,
    check_ollama_status,
    get_ollama_model_digest,
    llm,
    nl2sql,
    sql_validator,
)
from research.evaluation.dataset_inspector import compute_sha256, discover_source_databases
from research.evaluation.db_isolation import (
    SOURCE_DIR,
    create_isolated_working_copy,
    execute_readonly_sqlite,
    verify_source_hashes,
)
from research.evaluation.metrics.execution_accuracy import is_exact_match
from research.evaluation.metrics.result_comparison import compare_results
from research.evaluation.metrics.retrieval_metrics import compute_question_retrieval_metrics
from research.evaluation.verify_questions import load_questions_jsonl

EVAL_ROOT = Path(__file__).resolve().parent
CONFIG_PATH = EVAL_ROOT / "config" / "evaluation_config.json"
DATASETS_DIR = EVAL_ROOT / "datasets"
RESULTS_RAW_DIR = EVAL_ROOT / "results" / "raw"


def _get_git_info() -> Dict[str, Optional[str]]:
    def _run(args: List[str]) -> Optional[str]:
        try:
            out = subprocess.check_output(args, stderr=subprocess.DEVNULL, text=True).strip()
            return out or None
        except Exception:
            return None

    return {
        "git_commit_hash": _run(["git", "rev-parse", "HEAD"]),
        "git_branch": _run(["git", "rev-parse", "--abbrev-ref", "HEAD"]),
    }


def _get_hardware_info() -> Dict[str, Any]:
    info: Dict[str, Any] = {
        "os": platform.platform(),
        "python_version": platform.python_version(),
        "processor": platform.processor() or "unavailable",
        "cpu_count": os.cpu_count(),
        "ram_total_gb": "unavailable",
    }
    try:
        import ctypes

        class MEMORYSTATUSEX(ctypes.Structure):
            _fields_ = [
                ("dwLength", ctypes.c_ulong),
                ("dwMemoryLoad", ctypes.c_ulong),
                ("ullTotalPhys", ctypes.c_ulonglong),
                ("ullAvailPhys", ctypes.c_ulonglong),
                ("ullTotalPageFile", ctypes.c_ulonglong),
                ("ullAvailPageFile", ctypes.c_ulonglong),
                ("ullTotalVirtual", ctypes.c_ulonglong),
                ("ullAvailVirtual", ctypes.c_ulonglong),
                ("sullAvailExtendedVirtual", ctypes.c_ulonglong),
            ]

        mem = MEMORYSTATUSEX()
        mem.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
        if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(mem)):
            info["ram_total_gb"] = round(mem.ullTotalPhys / (1024 ** 3), 2)
    except Exception:
        pass
    return info


def _get_ollama_version() -> str:
    try:
        out = subprocess.check_output(["ollama", "--version"], stderr=subprocess.DEVNULL, text=True).strip()
        return out or "unavailable"
    except Exception:
        return "unavailable"


def _select_pilot_questions(questions: List[Dict[str, Any]], n: int = 5) -> List[Dict[str, Any]]:
    """Selects a balanced deterministic pilot subset (2 easy, 2 medium, 1 hard when n=5)."""
    if len(questions) <= n:
        return questions
    easy = [q for q in questions if q.get("difficulty") == "easy"]
    med = [q for q in questions if q.get("difficulty") == "medium"]
    hard = [q for q in questions if q.get("difficulty") == "hard"]
    selected = easy[:2] + med[:2] + hard[:1]
    if len(selected) < n:
        seen = {q["question_id"] for q in selected}
        for q in questions:
            if q["question_id"] not in seen:
                selected.append(q)
                seen.add(q["question_id"])
            if len(selected) >= n:
                break
    return selected[:n]


def _evaluate_single_question(
    q: Dict[str, Any],
    adapter: Any,
    working_db: Path,
    cfg: Dict[str, Any],
    max_retries: int,
    use_llm: bool = True,
) -> Dict[str, Any]:
    t_total0 = time.perf_counter()
    question_text = q["question"]
    top_k = int(cfg["retrieval"]["top_k"])
    temperature = float(cfg["llm"]["temperature"])
    num_predict = int(cfg["llm"]["num_predict"])
    top_p = float(cfg["llm"]["top_p"])
    timeout_s = float(cfg["execution"]["sql_timeout_seconds"])
    max_rows = int(cfg["execution"]["max_rows"])
    num_tol = float(cfg["comparison"]["numeric_tolerance"])

    # 1. Retrieval + Context Construction
    ctx_info = adapter.retrieve_and_build_context(question_text, top_k=top_k)
    context_text = ctx_info["context_text"]

    ret_metrics = compute_question_retrieval_metrics(
        retrieved_items=ctx_info.get("retrieved_items"),
        retrieved_tables=ctx_info.get("retrieved_tables"),
        expected_tables=q.get("expected_tables", []),
        expected_columns=q.get("expected_columns", []),
        retrieval_applicable=bool(ctx_info.get("retrieval_applicable")),
    )

    # 2. Initial SQL Generation
    prompt = nl2sql.build_sql_prompt(question_text, context_text)
    t_gen0 = time.perf_counter()
    gen_error: Optional[str] = None
    raw_response = ""
    if use_llm:
        try:
            raw_response = call_qwen(
                prompt,
                temperature=temperature,
                num_predict=num_predict,
                top_p=top_p,
                timeout_seconds=int(cfg["llm"]["timeout_seconds"]),
            )
        except Exception as exc:
            gen_error = str(exc)
    else:
        first_tbl = (ctx_info.get("retrieved_tables") or q.get("expected_tables") or ["sqlite_master"])[0]
        raw_response = json.dumps({"sql": f"SELECT COUNT(*) FROM \"{first_tbl}\";", "reasoning": "mock"})
    llm_gen_ms = (time.perf_counter() - t_gen0) * 1000.0

    initial_sql = nl2sql.parse_sql_response(raw_response) if raw_response else ""

    # 3. Initial Validation + Execution
    t_val0 = time.perf_counter()
    init_val = sql_validator.validate_sql(initial_sql, db_path=str(working_db))
    sql_val_ms = (time.perf_counter() - t_val0) * 1000.0

    gold_er = q.get("expected_result") or {}
    gold_rows = gold_er.get("rows", [])
    gold_cols = gold_er.get("columns", [])
    order_matters = bool(q.get("order_matters", False))

    t_exec0 = time.perf_counter()
    if init_val.get("valid"):
        init_exec = execute_readonly_sqlite(initial_sql, db_path=working_db, timeout_seconds=timeout_s, max_rows=max_rows)
    else:
        init_exec = {
            "success": False,
            "rows": [],
            "columns": [],
            "row_count": 0,
            "truncated": False,
            "execution_time_ms": 0.0,
            "error": "; ".join(e.get("message", "") for e in init_val.get("errors", [])),
        }
    sqlite_exec_ms = (time.perf_counter() - t_exec0) * 1000.0

    if init_exec["success"]:
        init_cmp = compare_results(
            gold_rows=gold_rows,
            pred_rows=init_exec["rows"],
            order_matters=order_matters,
            numeric_tolerance=num_tol,
            pred_truncated=bool(init_exec.get("truncated")),
            gold_columns=gold_cols,
            pred_columns=init_exec.get("columns"),
        )
    else:
        init_cmp = {"match": False, "reason": "execution_failed"}

    # 4. Bounded Self-Correction Loop (only if initial validation or execution failed)
    correction_history: List[Dict[str, Any]] = []
    current_sql = initial_sql
    current_val = init_val
    current_exec = init_exec
    t_corr0 = time.perf_counter()

    attempt = 0
    while (not current_val.get("valid") or not current_exec.get("success")) and attempt < max_retries and gen_error is None:
        attempt += 1
        err_detail = (
            "; ".join(e.get("message", "") for e in current_val.get("errors", []))
            if not current_val.get("valid")
            else str(current_exec.get("error") or "Unknown SQLite error")
        )
        corr_prompt = nl2sql.build_correction_prompt(
            question=question_text,
            failed_sql=current_sql,
            error_msg=err_detail,
            context_text=context_text,
        )
        t_c_gen0 = time.perf_counter()
        c_raw = ""
        c_gen_err: Optional[str] = None
        if use_llm:
            try:
                c_raw = call_qwen(
                    corr_prompt,
                    temperature=temperature,
                    num_predict=num_predict,
                    top_p=top_p,
                    timeout_seconds=int(cfg["llm"]["timeout_seconds"]),
                )
            except Exception as exc:
                c_gen_err = str(exc)
        else:
            c_raw = json.dumps({"sql": current_sql, "reasoning": "mock"})
        c_gen_ms = (time.perf_counter() - t_c_gen0) * 1000.0

        candidate_sql = nl2sql.parse_sql_response(c_raw) if c_raw else ""
        t_c_val0 = time.perf_counter()
        c_val = sql_validator.validate_sql(candidate_sql, db_path=str(working_db))
        sql_val_ms += (time.perf_counter() - t_c_val0) * 1000.0

        t_c_exec0 = time.perf_counter()
        if c_val.get("valid"):
            c_exec = execute_readonly_sqlite(candidate_sql, db_path=working_db, timeout_seconds=timeout_s, max_rows=max_rows)
        else:
            c_exec = {
                "success": False,
                "rows": [],
                "columns": [],
                "row_count": 0,
                "truncated": False,
                "execution_time_ms": 0.0,
                "error": "; ".join(e.get("message", "") for e in c_val.get("errors", [])),
            }
        sqlite_exec_ms += (time.perf_counter() - t_c_exec0) * 1000.0

        correction_history.append({
            "attempt": attempt,
            "previous_error": err_detail,
            "candidate_sql": candidate_sql,
            "validation_valid": bool(c_val.get("valid")),
            "validation_errors": c_val.get("errors", []),
            "execution_success": bool(c_exec.get("success")),
            "execution_error": c_exec.get("error"),
            "generation_time_ms": round(c_gen_ms, 3),
            "llm_error": c_gen_err,
        })

        current_sql = candidate_sql
        current_val = c_val
        current_exec = c_exec
        if c_gen_err is not None:
            gen_error = c_gen_err
            break

    self_corr_ms = (time.perf_counter() - t_corr0) * 1000.0

    if current_exec["success"]:
        final_cmp = compare_results(
            gold_rows=gold_rows,
            pred_rows=current_exec["rows"],
            order_matters=order_matters,
            numeric_tolerance=num_tol,
            pred_truncated=bool(current_exec.get("truncated")),
            gold_columns=gold_cols,
            pred_columns=current_exec.get("columns"),
        )
    else:
        final_cmp = {"match": False, "reason": "execution_failed"}

    total_ms = (time.perf_counter() - t_total0) * 1000.0

    return {
        "question_id": q["question_id"],
        "dataset": q["dataset"],
        "configuration": adapter.config_id,
        "difficulty": q.get("difficulty"),
        "category": q.get("category"),
        "review_status": q.get("review_status"),
        "question": question_text,
        "gold_sql": q["gold_sql"],
        "initial_sql": initial_sql,
        "final_sql": current_sql,
        "exact_match": is_exact_match(q["gold_sql"], current_sql),
        "initial_validation_valid": bool(init_val.get("valid")),
        "initial_validation_errors": init_val.get("errors", []),
        "final_validation_valid": bool(current_val.get("valid")),
        "final_validation_errors": current_val.get("errors", []),
        "initial_execution_success": bool(init_exec.get("success")),
        "initial_execution_error": init_exec.get("error"),
        "initial_execution_accurate": bool(init_cmp.get("match")),
        "initial_comparison_reason": init_cmp.get("reason"),
        "final_execution_success": bool(current_exec.get("success")),
        "final_execution_error": current_exec.get("error"),
        "final_execution_accurate": bool(final_cmp.get("match")),
        "final_comparison_reason": final_cmp.get("reason"),
        "final_row_count": current_exec.get("row_count", 0),
        "final_truncated": bool(current_exec.get("truncated")),
        "correction_attempts": len(correction_history),
        "correction_history": correction_history,
        "retrieved_tables": ctx_info.get("retrieved_tables"),
        "retrieved_columns": ctx_info.get("retrieved_columns"),
        "retrieval_metrics": ret_metrics,
        "llm_error": gen_error,
        "timings": {
            "retrieval_time_ms": ctx_info.get("retrieval_time_ms", 0.0),
            "context_construction_time_ms": ctx_info.get("context_construction_time_ms", 0.0),
            "llm_generation_time_ms": round(llm_gen_ms, 3),
            "sql_validation_time_ms": round(sql_val_ms, 3),
            "self_correction_time_ms": round(self_corr_ms, 3),
            "sqlite_execution_time_ms": round(sqlite_exec_ms, 3),
            "total_latency_ms": round(total_ms, 3),
        },
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


def run_evaluation(
    dataset: str = "all",
    configuration: str = "all",
    limit: Optional[int] = None,
    max_retries: int = 2,
    resume: bool = False,
    pilot: bool = False,
    run_id: Optional[str] = None,
    disable_correction: bool = False,
    approved_only: bool = False,
    use_llm: bool = True,
) -> Dict[str, Any]:
    cfg = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    if disable_correction:
        max_retries = 0

    if use_llm:
        ollama_health = check_ollama_status()
        if not ollama_health.get("ollama_reachable") or not ollama_health.get("model_available"):
            raise RuntimeError(
                f"Ollama prerequisite unavailable: {ollama_health}. "
                f"Ensure 'ollama serve' is running and model '{llm.MODEL_NAME}' is pulled."
            )

    datasets = ["northwind", "chinook"] if dataset == "all" else [dataset.lower()]
    configs = ["A", "B", "C", "D"] if configuration.lower() == "all" else [configuration.upper()]

    if not run_id:
        prefix = "pilot" if pilot else "eval"
        run_id = f"{prefix}_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}"

    RESULTS_RAW_DIR.mkdir(parents=True, exist_ok=True)
    raw_jsonl_path = RESULTS_RAW_DIR / f"{run_id}.jsonl"
    manifest_path = RESULTS_RAW_DIR / f"{run_id}_manifest.json"

    # Source hash check BEFORE run
    pre_hashes = verify_source_hashes()
    source_dbs = discover_source_databases(SOURCE_DIR)

    # Load already-completed keys when resuming
    completed_keys = set()
    if resume and raw_jsonl_path.exists():
        with open(raw_jsonl_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                rec = json.loads(line)
                completed_keys.add((rec["dataset"], rec["configuration"], rec["question_id"]))

    effective_limit = int(cfg["pilot"]["questions_per_dataset"]) if pilot else limit
    prep_summaries: Dict[str, Any] = {}
    question_set_hashes: Dict[str, str] = {}
    working_db_hashes: Dict[str, str] = {}
    completed_count = len(completed_keys)
    failed_count = 0

    for ds in datasets:
        q_file = DATASETS_DIR / f"{ds}_questions.jsonl"
        question_set_hashes[ds] = compute_sha256(q_file)
        questions = load_questions_jsonl(q_file)
        if approved_only:
            questions = [q for q in questions if q.get("review_status") == "approved_for_evaluation"]
        if pilot:
            questions = _select_pilot_questions(questions, n=int(cfg["pilot"]["questions_per_dataset"]))
        elif effective_limit is not None:
            questions = questions[:effective_limit]

        working_db = create_isolated_working_copy(ds, run_id)
        working_db_hashes[ds] = compute_sha256(working_db)

        for cfg_id in configs:
            adapter = get_adapter(cfg_id)
            prep_info = adapter.prepare(working_db, ds, use_llm=use_llm)
            prep_summaries[f"{ds}_{cfg_id}"] = prep_info

            for q in questions:
                key = (ds, cfg_id, q["question_id"])
                if key in completed_keys:
                    continue

                rec = _evaluate_single_question(
                    q=q,
                    adapter=adapter,
                    working_db=working_db,
                    cfg=cfg,
                    max_retries=max_retries,
                    use_llm=use_llm,
                )
                rec["run_id"] = run_id

                # Immediately persist completed record to JSONL
                with open(raw_jsonl_path, "a", encoding="utf-8") as f:
                    f.write(json.dumps(rec, ensure_ascii=False) + "\n")

                completed_keys.add(key)
                completed_count += 1
                if rec.get("llm_error"):
                    failed_count += 1

    # Source hash check AFTER run
    post_hashes = verify_source_hashes({k: v["sha256"] for k, v in pre_hashes.items()})
    git_info = _get_git_info()

    manifest = {
        "run_id": run_id,
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "pilot_mode": pilot,
        "disable_correction": disable_correction,
        "approved_only": approved_only,
        "git_commit_hash": git_info["git_commit_hash"] or "unavailable",
        "git_branch": git_info["git_branch"] or "unavailable",
        "datasets": datasets,
        "configurations": configs,
        "source_database_hashes_before": {k: v["sha256"] for k, v in pre_hashes.items()},
        "source_database_hashes_after": {k: v["sha256"] for k, v in post_hashes.items()},
        "source_hashes_unchanged": all(v["matched"] for v in post_hashes.values()),
        "working_database_hashes": working_db_hashes,
        "question_set_hashes": question_set_hashes,
        "model_name": llm.MODEL_NAME if use_llm else "mock_offline",
        "ollama_version": _get_ollama_version() if use_llm else "unavailable",
        "model_digest": get_ollama_model_digest() if use_llm else "unavailable",
        "embedding_model": cfg["retrieval"]["embedding_model"],
        "embedding_dimension": cfg["retrieval"]["embedding_dimension"],
        "faiss_index_type": cfg["retrieval"]["faiss_index_type"],
        "top_k": cfg["retrieval"]["top_k"],
        "sqlglot_version": getattr(sqlglot, "__version__", "unavailable"),
        "max_retries": max_retries,
        "generation_temperature": cfg["llm"]["temperature"],
        "numeric_tolerance": cfg["comparison"]["numeric_tolerance"],
        "evaluation_script_version": cfg["framework_version"],
        "hardware": _get_hardware_info(),
        "preparation_summaries": prep_summaries,
        "run_status": "completed",
        "completed_questions": completed_count,
        "failed_questions": failed_count,
        "raw_results_path": str(raw_jsonl_path),
    }

    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2, ensure_ascii=False)

    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description="SchemaSense AI NL-to-SQL Evaluation Runner")
    parser.add_argument("--dataset", default="all", choices=["northwind", "chinook", "all"])
    parser.add_argument("--configuration", default="all", choices=["A", "B", "C", "D", "all", "a", "b", "c", "d"])
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--max-retries", type=int, default=2)
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--pilot", action="store_true")
    parser.add_argument("--run-id", default=None)
    parser.add_argument("--disable-correction", action="store_true")
    parser.add_argument("--approved-only", action="store_true")
    args = parser.parse_args()

    manifest = run_evaluation(
        dataset=args.dataset,
        configuration=args.configuration,
        limit=args.limit,
        max_retries=args.max_retries,
        resume=args.resume,
        pilot=args.pilot,
        run_id=args.run_id,
        disable_correction=args.disable_correction,
        approved_only=args.approved_only,
    )
    print(f"Run completed: {manifest['run_id']} ({manifest['completed_questions']} evaluations)")
    print(f"Raw results: {manifest['raw_results_path']}")


if __name__ == "__main__":
    main()
