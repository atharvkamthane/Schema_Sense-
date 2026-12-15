"""Base class and shared helpers for experimental configuration adapters."""

from __future__ import annotations

import json
import sqlite3
import time
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any, Dict, List, Optional

from research.evaluation.backend_bridge import nl2sql, semantic_embeddings, semantic_metadata
from research.evaluation.dataset_inspector import compute_sha256

EVAL_ROOT = Path(__file__).resolve().parents[1]
METADATA_DIR = EVAL_ROOT / "metadata"
INDEX_DIR = EVAL_ROOT / "indexes"


class BaseEvaluationAdapter(ABC):
    config_id: str = ""
    config_name: str = ""
    uses_semantic_metadata: bool = False
    uses_vector_retrieval: bool = False

    def __init__(self) -> None:
        self.db_path: Optional[Path] = None
        self.dataset_name: str = ""
        self.prep_info: Dict[str, Any] = {}

    @abstractmethod
    def prepare(self, db_path: Path, dataset_name: str, use_llm: bool = True) -> Dict[str, Any]:
        """Prepares isolated schema/metadata/index artifacts once per dataset."""

    @abstractmethod
    def retrieve_and_build_context(self, question: str, top_k: int = 8) -> Dict[str, Any]:
        """Retrieves relevant schema (if enabled) and builds the prompt context string."""


class _FAISSAdapterBase(BaseEvaluationAdapter):
    """Shared FAISS + nl2sql.build_sql_context logic for configurations B, C, and D."""

    artifact_suffix: str = ""

    def __init__(self) -> None:
        super().__init__()
        self.metadata_path: Optional[Path] = None
        self.index_path: Optional[Path] = None
        self.mapping_path: Optional[Path] = None
        self.meta_path: Optional[Path] = None

    def _artifact_paths(self, dataset_name: str) -> None:
        METADATA_DIR.mkdir(parents=True, exist_ok=True)
        INDEX_DIR.mkdir(parents=True, exist_ok=True)
        prefix = f"{dataset_name.lower()}_{self.artifact_suffix}"
        self.metadata_path = METADATA_DIR / f"{prefix}.json"
        self.index_path = INDEX_DIR / f"{prefix}.faiss"
        self.mapping_path = INDEX_DIR / f"{prefix}_mapping.json"
        self.meta_path = INDEX_DIR / f"{prefix}_index_meta.json"

    def _ensure_faiss_index(self) -> float:
        assert self.metadata_path and self.index_path and self.mapping_path and self.meta_path and self.db_path
        t0 = time.perf_counter()
        semantic_embeddings.invalidate_semantic_cache()
        semantic_metadata.invalidate_metadata_cache()
        metadata = semantic_metadata.load_metadata(str(self.metadata_path))
        if metadata is None:
            raise RuntimeError(f"Failed to load metadata from {self.metadata_path}")

        stale = semantic_embeddings.is_index_stale(
            index_path=str(self.index_path),
            mapping_path=str(self.mapping_path),
            meta_path=str(self.meta_path),
            metadata_path=str(self.metadata_path),
            db_path=str(self.db_path),
        )
        if stale:
            semantic_embeddings.build_index(
                metadata=metadata,
                index_path=str(self.index_path),
                mapping_path=str(self.mapping_path),
                meta_path=str(self.meta_path),
            )
        else:
            semantic_embeddings.load_index(
                index_path=str(self.index_path),
                mapping_path=str(self.mapping_path),
                meta_path=str(self.meta_path),
                metadata_path=str(self.metadata_path),
                db_path=str(self.db_path),
            )
        return (time.perf_counter() - t0) * 1000.0

    def retrieve_and_build_context(self, question: str, top_k: int = 8) -> Dict[str, Any]:
        assert self.metadata_path and self.index_path and self.mapping_path and self.meta_path and self.db_path
        semantic_embeddings.invalidate_semantic_cache()
        semantic_metadata.invalidate_metadata_cache()

        t_ret0 = time.perf_counter()
        retrieved_items = semantic_embeddings.retrieve(
            query_text=question,
            top_k=top_k,
            metadata_path=str(self.metadata_path),
            index_path=str(self.index_path),
            mapping_path=str(self.mapping_path),
            meta_path=str(self.meta_path),
            db_path=str(self.db_path),
        )
        retrieval_ms = (time.perf_counter() - t_ret0) * 1000.0

        t_ctx0 = time.perf_counter()
        context_text, context_summary = nl2sql.build_sql_context(
            retrieved_items=retrieved_items,
            metadata_path=str(self.metadata_path),
            expand_relationships=True,
        )
        context_ms = (time.perf_counter() - t_ctx0) * 1000.0

        return {
            "context_text": context_text,
            "retrieved_items": [
                {
                    "type": item.get("type"),
                    "table": item.get("table"),
                    "column": item.get("column"),
                    "score": item.get("score"),
                }
                for item in retrieved_items
            ],
            "retrieved_tables": context_summary.get("tables", []),
            "direct_tables": context_summary.get("direct_tables", []),
            "expanded_tables": context_summary.get("expanded_tables", []),
            "retrieved_columns": context_summary.get("columns", []),
            "retrieved_relationships": context_summary.get("relationships", []),
            "retrieval_applicable": True,
            "retrieval_time_ms": round(retrieval_ms, 3),
            "context_construction_time_ms": round(context_ms, 3),
        }
