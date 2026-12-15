"""Experimental configuration adapters (A, B, C, D) for SchemaSense AI evaluation."""

from research.evaluation.adapters.raw_schema import RawSchemaAdapter
from research.evaluation.adapters.structural_retrieval import StructuralRetrievalAdapter
from research.evaluation.adapters.deterministic_metadata import DeterministicMetadataAdapter
from research.evaluation.adapters.semantic_metadata import SemanticMetadataAdapter

ADAPTER_REGISTRY = {
    "A": RawSchemaAdapter,
    "B": StructuralRetrievalAdapter,
    "C": DeterministicMetadataAdapter,
    "D": SemanticMetadataAdapter,
}


def get_adapter(config_id: str):
    key = config_id.strip().upper()
    if key not in ADAPTER_REGISTRY:
        raise ValueError(f"Unknown configuration '{config_id}'. Expected one of: {list(ADAPTER_REGISTRY.keys())}")
    return ADAPTER_REGISTRY[key]()
