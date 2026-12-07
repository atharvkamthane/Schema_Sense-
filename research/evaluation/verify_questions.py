"""
Gold SQL verification and human-review checklist generator.

Validates every gold SQL query against the active SQLGlot validator and executes it
against an isolated read-only copy of the dataset, populating gold_execution_status
and expected_result while preserving honest review_status ('pending_human_review'
unless already reviewed/approved).
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List

from research.evaluation.backend_bridge import sql_validator
from research.evaluation.db_isolation import SOURCE_DIR, execute_readonly_sqlite
from research.evaluation.dataset_inspector import discover_source_databases

DATASETS_DIR = Path(__file__).resolve().parent / "datasets"
REVIEW_MD_PATH = DATASETS_DIR / "question_review.md"


def load_questions_jsonl(path: Path) -> List[Dict[str, Any]]:
    questions: List[Dict[str, Any]] = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                questions.append(json.loads(line))
    return questions


def save_questions_jsonl(path: Path, questions: List[Dict[str, Any]]) -> None:
    with open(path, "w", encoding="utf-8") as f:
        for q in questions:
            f.write(json.dumps(q, ensure_ascii=False) + "\n")


def verify_dataset_questions(dataset_name: str, q_path: Path, db_path: Path) -> Dict[str, Any]:
    questions = load_questions_jsonl(q_path)
    passed = 0
    failed: List[Dict[str, str]] = []

    for q in questions:
        qid = q["question_id"]
        gold_sql = q["gold_sql"]
        val = sql_validator.validate_sql(gold_sql, db_path=str(db_path))
        if not val.get("valid"):
            q["gold_execution_status"] = "validation_failed"
            q["expected_result"] = None
            failed.append({"question_id": qid, "error": str(val.get("errors"))})
            continue

        exec_res = execute_readonly_sqlite(gold_sql, db_path=db_path, timeout_seconds=5.0, max_rows=500)
        if not exec_res["success"]:
            q["gold_execution_status"] = "execution_failed"
            q["expected_result"] = None
            failed.append({"question_id": qid, "error": str(exec_res.get("error"))})
            continue

        if exec_res["truncated"]:
            q["gold_execution_status"] = "truncated"
            q["expected_result"] = None
            failed.append({"question_id": qid, "error": "Gold query result exceeded max_rows=500"})
            continue

        q["gold_execution_status"] = "verified_success"
        q["expected_result"] = {
            "columns": exec_res["columns"],
            "row_count": exec_res["row_count"],
            "rows": exec_res["rows"],
        }
        passed += 1

    save_questions_jsonl(q_path, questions)
    return {"dataset": dataset_name, "total": len(questions), "passed": passed, "failed": failed}


def generate_review_markdown(all_questions: List[Dict[str, Any]], out_path: Path = REVIEW_MD_PATH) -> None:
    lines = [
        "# Evaluation Question Set — Human Review Checklist",
        "",
        "Each candidate question and its Gold SQL below has been automatically validated via SQLGlot",
        "and executed against a read-only copy of the corresponding SQLite database.",
        "To approve a question for final evaluation, change its `review_status` in the `.jsonl` file",
        "from `pending_human_review` to `approved_for_evaluation`.",
        "",
    ]
    for q in all_questions:
        er = q.get("expected_result") or {}
        preview_rows = er.get("rows", [])[:3]
        lines.extend([
            f"## {q['question_id']} ({q['dataset']} | {q['difficulty']} | {q['category']})",
            f"- **Review status:** `{q['review_status']}`",
            f"- **Gold execution status:** `{q['gold_execution_status']}` (rows: {er.get('row_count', 0)}, order_matters: `{q['order_matters']}`)",
            f"- **Question:** {q['question']}",
            f"- **Gold SQL:** `{q['gold_sql']}`",
            f"- **Expected tables:** `{q['expected_tables']}`",
            f"- **Sample result (first 3 rows):** `{preview_rows}`",
            "",
        ])
    with open(out_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


def main() -> None:
    discovered = discover_source_databases(SOURCE_DIR)
    all_q: List[Dict[str, Any]] = []
    for ds in ("northwind", "chinook"):
        q_path = DATASETS_DIR / f"{ds}_questions.jsonl"
        res = verify_dataset_questions(ds, q_path, discovered[ds])
        print(f"{ds}: {res['passed']}/{res['total']} verified_success | failed={res['failed']}")
        all_q.extend(load_questions_jsonl(q_path))
    generate_review_markdown(all_q)
    print(f"Review checklist written to {REVIEW_MD_PATH}")


if __name__ == "__main__":
    main()
