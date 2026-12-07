"""
Configuration A — Raw Schema Baseline.

Uses only actual structural SQLite schema information (table names, column names,
data types, primary keys, declared foreign keys). No semantic metadata, no aliases,
no sample values, and no vector retrieval.
"""

from __future__ import annotations

import sqlite3
import time
from pathlib import Path
from typing import Any, Dict, List

from research.evaluation.adapters.base import BaseEvaluationAdapter


def _quote_ident(name: str) -> str:
    return '"' + name.replace('"', '""') + '"'


class RawSchemaAdapter(BaseEvaluationAdapter):
    config_id = "A"
    config_name = "Raw Schema Baseline"
    uses_semantic_metadata = False
    uses_vector_retrieval = False

    def __init__(self) -> None:
        super().__init__()
        self._cached_context: str = ""
        self._table_names: List[str] = []

    def prepare(self, db_path: Path, dataset_name: str, use_llm: bool = True) -> Dict[str, Any]:
        t0 = time.perf_counter()
        self.db_path = Path(db_path).resolve()
        self.dataset_name = dataset_name

        conn = sqlite3.connect(f"file:{self.db_path.as_posix()}?mode=ro", uri=True)
        conn.execute("PRAGMA query_only = ON;")
        try:
            cur = conn.cursor()
            tables = [
                r[0]
                for r in cur.execute(
                    "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
                ).fetchall()
            ]
            lines: List[str] = [
                "DATABASE DIALECT: SQLite",
                "AVAILABLE TABLES & COLUMNS:",
            ]
            rel_lines: List[str] = []
            self._table_names = []

            for tname in tables:
                self._table_names.append(tname)
                cols = cur.execute(f"PRAGMA table_info({_quote_ident(tname)})").fetchall()
                fks = cur.execute(f"PRAGMA foreign_key_list({_quote_ident(tname)})").fetchall()
                fk_by_col = {fk[3]: f"{fk[2]}.{fk[4]}" for fk in fks}

                lines.append(f"\nTable: `{tname}`")
                lines.append("  Columns:")
                for col in cols:
                    cname = col[1]
                    ctype = col[2] or "TEXT"
                    pk_str = " PRIMARY KEY" if col[5] else ""
                    fk_str = f" FOREIGN KEY REFERENCES {fk_by_col[cname]}" if cname in fk_by_col else ""
                    lines.append(f"    - `{cname}` {ctype}{pk_str}{fk_str}")

                for fk in fks:
                    rel_lines.append(f"  - `{tname}.{fk[3]}` = `{fk[2]}.{fk[4]}`")

            if rel_lines:
                lines.append("\nRELATIONSHIPS (JOIN PATHS):")
                lines.extend(rel_lines)

            self._cached_context = "\n".join(lines)
        finally:
            conn.close()

        prep_ms = (time.perf_counter() - t0) * 1000.0
        self.prep_info = {
            "config_id": self.config_id,
            "metadata_generation_time_ms": round(prep_ms, 3),
            "index_build_time_ms": 0.0,
            "metadata_file_path": None,
            "metadata_file_hash": None,
            "cached": False,
        }
        return self.prep_info

    def retrieve_and_build_context(self, question: str, top_k: int = 8) -> Dict[str, Any]:
        t0 = time.perf_counter()
        ctx = self._cached_context
        ctx_ms = (time.perf_counter() - t0) * 1000.0
        return {
            "context_text": ctx,
            "retrieved_items": [],
            "retrieved_tables": None,
            "direct_tables": None,
            "expanded_tables": None,
            "retrieved_columns": None,
            "retrieved_relationships": None,
            "retrieval_applicable": False,
            "retrieval_time_ms": 0.0,
            "context_construction_time_ms": round(ctx_ms, 3),
        }
