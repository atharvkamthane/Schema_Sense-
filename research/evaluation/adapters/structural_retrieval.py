"""
Configuration B — Structural Retrieval.

Builds an isolated structural-only embedding corpus (table names, column names,
data types, primary keys, declared foreign keys — no LLM descriptions, no semantic
aliases, no business roles, no sample values) and retrieves via all-MiniLM-L6-v2 + FAISS.
"""

from __future__ import annotations

import json
import sqlite3
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

from research.evaluation.adapters.base import _FAISSAdapterBase
from research.evaluation.backend_bridge import semantic_metadata
from research.evaluation.dataset_inspector import compute_sha256


def _quote_ident(name: str) -> str:
    return '"' + name.replace('"', '""') + '"'


class StructuralRetrievalAdapter(_FAISSAdapterBase):
    config_id = "B"
    config_name = "Structural Retrieval"
    uses_semantic_metadata = False
    uses_vector_retrieval = True
    artifact_suffix = "configB_structural"

    def prepare(self, db_path: Path, dataset_name: str, use_llm: bool = True) -> Dict[str, Any]:
        self.db_path = Path(db_path).resolve()
        self.dataset_name = dataset_name
        self._artifact_paths(dataset_name)
        assert self.metadata_path is not None

        t0 = time.perf_counter()
        fingerprint = semantic_metadata.get_database_fingerprint(str(self.db_path))
        existing = semantic_metadata.load_metadata(str(self.metadata_path))
        cached = (
            existing is not None
            and existing.get("database_fingerprint") == fingerprint
        )

        if not cached:
            conn = sqlite3.connect(f"file:{self.db_path.as_posix()}?mode=ro", uri=True)
            conn.execute("PRAGMA query_only = ON;")
            try:
                cur = conn.cursor()
                table_names = [
                    r[0]
                    for r in cur.execute(
                        "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
                    ).fetchall()
                ]
                tables_meta: Dict[str, Dict[str, Any]] = {}
                for tname in table_names:
                    row_count = cur.execute(f"SELECT COUNT(*) FROM {_quote_ident(tname)}").fetchone()[0]
                    raw_cols = cur.execute(f"PRAGMA table_info({_quote_ident(tname)})").fetchall()
                    raw_fks = cur.execute(f"PRAGMA foreign_key_list({_quote_ident(tname)})").fetchall()
                    fk_by_col = {fk[3]: f"{fk[2]}.{fk[4]}" for fk in raw_fks}

                    cols_obs: Dict[str, Dict[str, Any]] = {}
                    for col in raw_cols:
                        cname = col[1]
                        cols_obs[cname] = {
                            "type": col[2] or "TEXT",
                            "is_pk": bool(col[5]),
                            "is_fk": cname in fk_by_col,
                            "fk_reference": fk_by_col.get(cname),
                        }

                    rels = [
                        {
                            "source_table": tname,
                            "source_col": fk[3],
                            "target_table": fk[2],
                            "target_col": fk[4],
                            "type": "foreign_key",
                        }
                        for fk in raw_fks
                    ]

                    tables_meta[tname] = {
                        "observed": {
                            "row_count": row_count,
                            "columns": cols_obs,
                            "relationships": rels,
                        },
                        "generated": {
                            "table_description": "",
                            "business_domain": "",
                            "semantic_aliases": [],
                            "columns": {},
                        },
                    }

                doc = {
                    "version": "1.0.0",
                    "generated_at": datetime.now(timezone.utc).isoformat(),
                    "generator": "structural_retrieval.py",
                    "model": "structural_only",
                    "database_file": self.db_path.name,
                    "database_fingerprint": fingerprint,
                    "table_count": len(tables_meta),
                    "tables": tables_meta,
                }
                with open(self.metadata_path, "w", encoding="utf-8") as f:
                    json.dump(doc, f, indent=2, ensure_ascii=False)
            finally:
                conn.close()

        meta_ms = (time.perf_counter() - t0) * 1000.0
        index_ms = self._ensure_faiss_index()

        self.prep_info = {
            "config_id": self.config_id,
            "metadata_generation_time_ms": round(meta_ms, 3),
            "index_build_time_ms": round(index_ms, 3),
            "metadata_file_path": str(self.metadata_path),
            "metadata_file_hash": compute_sha256(self.metadata_path),
            "cached": cached,
        }
        return self.prep_info
