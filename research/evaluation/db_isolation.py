"""
Database isolation, SHA-256 integrity verification, and strict read-only SQLite execution
for the SchemaSense AI NL-to-SQL evaluation framework.
"""

from __future__ import annotations

import hashlib
import shutil
import sqlite3
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

from research.evaluation.dataset_inspector import compute_sha256, discover_source_databases

EVAL_ROOT = Path(__file__).resolve().parent
SOURCE_DIR = EVAL_ROOT / "datasets" / "source"
WORKING_DIR = EVAL_ROOT / "datasets" / "working"


def verify_source_hashes(expected_hashes: Optional[Dict[str, str]] = None) -> Dict[str, Dict[str, Any]]:
    """
    Verifies that source databases in datasets/source/ exist and match expected SHA-256 hashes.
    Returns per-dataset hash status.
    """
    discovered = discover_source_databases(SOURCE_DIR)
    report: Dict[str, Dict[str, Any]] = {}
    for name, path in discovered.items():
        actual = compute_sha256(path)
        expected = (expected_hashes or {}).get(name)
        report[name] = {
            "path": str(path),
            "sha256": actual,
            "expected_sha256": expected,
            "matched": (actual == expected) if expected is not None else True,
        }
    return report


def create_isolated_working_copy(
    dataset_name: str,
    run_id: str,
    source_dir: Path = SOURCE_DIR,
    working_dir: Path = WORKING_DIR,
) -> Path:
    """
    Creates an isolated working copy of the source SQLite database for a specific run.
    Never modifies the source database or the application's active database.
    """
    discovered = discover_source_databases(source_dir)
    key = dataset_name.lower()
    if key not in discovered:
        raise FileNotFoundError(f"Source database for dataset '{dataset_name}' not found in {source_dir}")

    src_path = discovered[key]
    run_dir = working_dir / run_id
    run_dir.mkdir(parents=True, exist_ok=True)
    dst_path = run_dir / src_path.name
    shutil.copy2(src_path, dst_path)
    return dst_path


def execute_readonly_sqlite(
    sql: str,
    db_path: Path,
    timeout_seconds: float = 5.0,
    max_rows: int = 500,
) -> Dict[str, Any]:
    """
    Executes SQL against an isolated SQLite database using:
    - URI mode=ro
    - PRAGMA query_only = ON
    - SQLite progress handler timeout
    - Result-size truncation detection
    """
    start = time.perf_counter()
    resolved = Path(db_path).resolve()
    if not resolved.exists():
        return {
            "success": False,
            "rows": [],
            "columns": [],
            "row_count": 0,
            "truncated": False,
            "execution_time_ms": 0.0,
            "error": f"Database file not found: {resolved}",
        }

    conn: Optional[sqlite3.Connection] = None
    try:
        conn = sqlite3.connect(f"file:{resolved.as_posix()}?mode=ro", uri=True)
        conn.execute("PRAGMA query_only = ON;")
        if timeout_seconds > 0:
            deadline = time.monotonic() + timeout_seconds

            def _progress() -> int:
                return 1 if time.monotonic() > deadline else 0

            conn.set_progress_handler(_progress, 10000)

        conn.row_factory = sqlite3.Row
        cur = conn.cursor()
        cur.execute(sql)
        fetched = cur.fetchmany(max_rows + 1)
        truncated = len(fetched) > max_rows
        if truncated:
            fetched = fetched[:max_rows]

        columns = [desc[0] for desc in (cur.description or [])]
        rows = [[row[i] for i in range(len(columns))] for row in fetched]
        elapsed_ms = (time.perf_counter() - start) * 1000.0

        return {
            "success": True,
            "rows": rows,
            "columns": columns,
            "row_count": len(rows),
            "truncated": truncated,
            "execution_time_ms": round(elapsed_ms, 3),
            "error": None,
        }
    except Exception as exc:
        elapsed_ms = (time.perf_counter() - start) * 1000.0
        return {
            "success": False,
            "rows": [],
            "columns": [],
            "row_count": 0,
            "truncated": False,
            "execution_time_ms": round(elapsed_ms, 3),
            "error": str(exc),
        }
    finally:
        if conn is not None:
            try:
                conn.close()
            except Exception:
                pass
