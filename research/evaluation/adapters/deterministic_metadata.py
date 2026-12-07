"""
Configuration C — Deterministic Semantic Metadata.

Reuses Backend/backend/semantic_metadata.generate_all_metadata(..., use_llm=False)
to generate deterministic statistical + heuristic semantic metadata (table/column
descriptions, business roles, semantic aliases) without any LLM calls, then indexes
and retrieves via FAISS.
"""

from __future__ import annotations

import time
from pathlib import Path
from typing import Any, Dict

from research.evaluation.adapters.base import _FAISSAdapterBase
from research.evaluation.backend_bridge import semantic_metadata
from research.evaluation.dataset_inspector import compute_sha256


class DeterministicMetadataAdapter(_FAISSAdapterBase):
    config_id = "C"
    config_name = "Deterministic Semantic Metadata"
    uses_semantic_metadata = True
    uses_vector_retrieval = True
    artifact_suffix = "configC_deterministic"

    def prepare(self, db_path: Path, dataset_name: str, use_llm: bool = True) -> Dict[str, Any]:
        self.db_path = Path(db_path).resolve()
        self.dataset_name = dataset_name
        self._artifact_paths(dataset_name)
        assert self.metadata_path is not None

        t0 = time.perf_counter()
        semantic_metadata.invalidate_metadata_cache()
        stale = semantic_metadata.is_metadata_stale(
            metadata_path=str(self.metadata_path),
            db_path=str(self.db_path),
        )
        cached = not stale
        if stale:
            semantic_metadata.generate_all_metadata(
                db_path=str(self.db_path),
                metadata_path=str(self.metadata_path),
                use_llm=False,
            )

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
